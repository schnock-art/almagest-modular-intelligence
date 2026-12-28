"""Frozen K1 paired populations and resumable import ledger."""

from k1_core import (
    np,
    learn,
    setup,
    sample,
    fit,
    score,
    apply,
    rng,
    relative,
    unit,
    diversity,
    encode,
    digest,
)
from k1_port import Slot, offer, adapter, active, relative_head
from m314_store import BASE, read, save, exclusive, signature
from time import perf_counter_ns as clock
from dataclasses import replace, asdict

DOMAINS = ("layout", "meter")
BUDGETS = (1, 2, 4, 8, 16, 32, 64, 128, 256)


def timing(fn, n):
    start = clock()
    for _ in range(n):
        fn()
    return (clock() - start) / n


def costs(a, b, x, y, u, v, p, q, r, validation, seed):
    # Warmed setup and steady state, all heads here predict the primary task only.
    z = a(x)

    def anchored():
        pair = p[:64].copy()
        ca = a(pair)
        cb = b(pair)
        h = relative_head(z, y[:, :1], ca)
        pred = apply(h, relative(b(r), cb))
        return h, cb, score(pred[:, 0], validation[:, 0])

    def local():
        m = fit(b(u), v[:, :1])
        return m, score(apply(m, b(r))[:, 0], validation[:, 0])

    h, c, _ = anchored()
    m, _ = local()

    def ready():
        pair = p[:64].copy()
        cb = b(pair)
        return score(apply(h, relative(b(r), cb))[:, 0], validation[:, 0])

    jobs = dict(
        anchor=lambda: apply(h, relative(b(q), c)) > 0,
        native=lambda: apply(m, b(q)) > 0,
        setup_anchor=anchored,
        setup_native=local,
        ready=ready,
    )
    order = list(jobs)
    rng(seed, "time").shuffle(order)
    results = {}
    for name in order:
        jobs[name]()
        results[name] = timing(jobs[name], 32 if name in ("anchor", "native") else 8)
    return results


def masked(domain, task):
    mask = np.ones(4 if domain == "layout" else 6)
    dims = ([0, 2], [1, 3]) if domain == "layout" else ([0, 1], [2, 3])
    mask[dims[task]] = 0
    return mask


def trial(domain, seed):
    a, b, x, y, u, v, p = setup(domain, seed)

    def draw(role, n):
        return sample(domain, rng(seed, role), n)

    z = a(x)
    m = fit(z, y)
    l = fit(b(u), v)
    screen, truth = draw("screen", 128)
    native = [
        score(apply(h, e(screen))[:, 0], truth[:, 0]) for h, e in [(m, a), (l, b)]
    ]
    out = dict(seed=seed, screen=native, eligible=min(native) >= 0.85)
    if not out["eligible"]:
        return out
    r, rv = draw("validation", 128)
    diag = {k: draw(f"diagnose-{k}", 32) for k in (8, 12, 16)}
    requests = active(a, b, p, z, y, m, diag)
    selected = diversity(b(p), 16)
    # Frozen offer for the primary 64-anchor route.
    ca = a(p[:64])
    cb = b(p[:64])
    h = relative_head(z, y, ca)
    ticket = offer(domain, a, b, p[:64], h, cb, f"{seed}/donor")
    slot = Slot(domain, b, l)

    def certify(t=ticket, obs=p[:64], codes=cb):
        return slot.certify(t, obs, h, codes, r, rv[:, 0], f"{seed}/validation")

    guards = [
        certify(replace(ticket, task="other")),
        certify(obs=p[:64][::-1]),
        certify(replace(ticket, recipient="old")),
        certify(codes=cb[::-1]),
    ]
    assert guards == ["scope", "order", "revision", "binding"]
    state = certify()
    q, labels = draw("final", 256)

    def quality(pred, labs=labels):
        return [score(pred[:, i], labs[:, i]) for i in range(2)]

    def foreign(head, encoder, anchors, metric="cos", obs=q):
        return apply(head, relative(encoder(obs), anchors, metric))

    baseline = apply(l, b(q))
    installed = slot.predict(q)
    assert np.array_equal(installed[:, 1], baseline[:, 1])
    primary = foreign(h, b, cb)
    assert np.allclose(
        installed[:, 0], primary[:, 0] if state == "accepted" else baseline[:, 0]
    )
    new = learn(draw("updated", 512)[0], rng(seed, "init-new"))
    if state == "accepted":
        slot.encoder = new
        try:
            slot.predict(q)
        except ValueError:
            pass
        else:
            raise AssertionError("stale slot")
        slot.encoder = b
    slot.rollback()
    assert np.array_equal(slot.predict(q), baseline)
    scores = dict(
        donor=quality(apply(m, a(q))),
        native=quality(baseline),
        raw=quality(apply(m, b(q))),
        installed=quality(installed),
        native64=quality(apply(fit(b(u[:64]), v[:64]), b(q))),
    )
    for k in BUDGETS:
        ac = a(p[:k])
        scores[f"k{k}"] = quality(foreign(relative_head(z, y, ac), b, b(p[:k])))
    for k in (8, 16):
        chosen = p[selected[:k]]
        scores[f"far{k}"] = quality(
            foreign(relative_head(z, y, a(chosen)), b, b(chosen))
        )
    for metric in ("center", "distance", "norm", "rank"):
        scores[metric] = quality(
            foreign(relative_head(z, y, ca, metric), b, cb, metric)
        )
    for kind in ("linear", "ridge", "orthogonal"):
        scores[kind] = quality(apply(m, apply(adapter(ca, cb, kind), b(q))))
    rot = np.linalg.qr(rng(seed, "orthogonal").normal(size=(16, 16)))[0]
    scores["random"] = quality(apply(m, b(q) @ rot))
    az = a(q)
    donor_rel = apply(h, relative(az, ca))
    scores["identity"] = quality(donor_rel)
    changes = {
        "rotation": lambda x: x @ rot,
        "scale": lambda x: x * 3,
        "translate": lambda x: x + 2,
        "anisotropic": lambda x: x * np.geomspace(0.1, 10, 16),
        "nonlinear": lambda x: x**3,
    }
    agreement = {}
    for name, f in changes.items():
        rel = relative(f(az), f(ca))
        pred = apply(h, rel)
        agreement[name] = [
            score(pred[:, 0], donor_rel[:, 0] > 0),
            float(abs(rel - relative(az, ca)).max()),
        ]
    center = relative(az, ca, "center")
    agreement["recenter_error"] = float(
        abs(center - relative(az + 2, ca + 2, "center")).max()
    )
    alignment = float(
        np.mean((unit(relative(az, ca)) * unit(relative(b(q), cb))).sum(1))
    )
    # Recipient-controlled perturbations. Each guard uses validation alone.
    controls = {}

    def check(name, enc, c, flip=False):
        val = foreign(h, enc, c, obs=r)
        gold = ~rv if flip else rv
        rates = [score(val[:k, 0], gold[:k, 0]) for k in (16, 32, 64, 128)]
        final = foreign(h, enc, c)
        controls[name] = dict(
            validation=rates,
            accept=rates[-1] >= 0.85,
            final=quality(final, ~labels if flip else labels),
        )

    check("clean", b, cb)
    assert controls["clean"]["accept"] == (state == "accepted")
    check("inverted", b, cb, True)
    check("shuffle", b, cb[rng(seed, "shuffle").permutation(64)])
    check("order", b, cb[::-1])
    corr = cb.copy()
    corr[:16] = corr[:16][::-1]
    check("corrupt", b, corr)
    check("duplicate", b, np.repeat(cb[:1], 64, axis=0))
    check("near_duplicate", b, cb[:1] + 1e-7 * cb)
    check("stale", new, cb)
    check("updated", new, new(p[:64]))
    check("preprocess", lambda x: b(-x), cb)
    # Education changes, losses and dimension probes include a new local head.
    sizes = {}
    for name, d in [
        ("8", 8),
        ("32", 32),
        ("64", 64),
        ("special", 16),
        ("partial", 16),
        ("erased", 16),
    ]:
        school = draw("school-b", 512)[0]
        mask = None
        if name == "special":
            school = school + np.array([1.0] + [0.0] * (school.shape[1] - 1))
        if name in ("partial", "erased"):
            mask = masked(domain, int(name == "partial"))
        e = learn(school, rng(seed, "init-b"), d, mask)
        check(name, e, e(p[:64]))
        native_model = fit(e(u), v)
        sizes[name] = dict(
            native=quality(apply(native_model, e(q))),
            transfer=controls[name]["final"],
            screen=score(apply(native_model, e(screen))[:, 0], truth[:, 0]),
        )
    # New input distribution with unchanged semantics.
    shifted, sy = draw("shift", 256)
    shifted *= 2
    scores["shift"] = quality(foreign(h, b, cb, obs=shifted), sy)
    scores["shift_native"] = quality(apply(l, b(shifted)), sy)
    for policy, log in requests.items():
        for entry in log["records"]:
            fixed = p[entry["indices"]]
            entry["final"] = quality(
                foreign(relative_head(z, y, a(fixed)), b, b(fixed))
            )
    sv = np.linalg.svd(unit(cb), compute_uv=False)
    out.update(
        scores=scores,
        controls=controls,
        sizes=sizes,
        requests=requests,
        agreement=agreement,
        alignment=alignment,
        rank=float(sv.sum() ** 2 / (sv @ sv)),
        condition=float(sv[0] / sv[-1]),
        offer=asdict(ticket),
        state=state,
        rollback=True,
        guards=guards,
    )
    if domain == "layout":
        out["costs"] = costs(a, b, x, y, u, v, p, q, r, rv, seed)
    return out


def pin():
    return digest(
        encode(
            signature(
                ["docs/k1-protocol.md"]
                + ["experiments/k1_" + f + ".py" for f in ("core", "port", "trial")]
            )
        )
    )


def path(n, d, b):
    return BASE / "k1" / str(n) / f"{d}-{b}.bin"


def run(n):
    key = pin()
    with exclusive(BASE / "benchmark.lock"):
        for b in range(64):
            for j, d in enumerate(DOMAINS):
                f = path(n, d, b)
                seed = 1200000 + 10000 * j + b
                if not f.exists():
                    save(f, key + str(seed), trial(d, seed))
                read(f, key + str(seed), verify_only=True)
    print("128 blocks", key)
