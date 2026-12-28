"""K1 local research demonstrations. These use a separate illustration population."""

import json, re
from dataclasses import asdict
from time import perf_counter_ns as clock
from k1_trial import (
    setup,
    sample,
    rng,
    fit,
    apply,
    relative,
    relative_head,
    Slot,
    offer,
    score,
    active,
    adapter,
    run,
    np,
)


def example():
    seed = 1800000

    def draw(role, n):
        return sample("meter", rng(seed, role), n)

    start = clock()
    a, b, x, y, u, v, p = setup("meter", seed)
    z = a(x)
    donor = fit(z, y)
    local = fit(b(u), v)
    ready = clock()
    diagnostics = {k: draw(f"diagnose-{k}", 32) for k in (8, 12, 16)}
    log = active(a, b, p, z, y, donor, diagnostics)["disagree"]
    records = log["records"][: log["stop"] - 7]
    chosen = records[-1]["indices"]
    obs = p[chosen]
    ca, cb = a(obs), b(obs)
    h = relative_head(z, y, ca)
    ticket = offer("meter", a, b, obs, h, cb, "demo/donor")
    slot = Slot("meter", b, local)
    fitted = clock()
    val, labels = draw("validation", 128)
    state = slot.certify(ticket, obs, h, cb, val, labels[:, 0], "demo/validation")
    validated = clock()
    q, gold = draw("final", 256)
    baseline = apply(local, b(q))
    installed = slot.predict(q)
    raw = apply(donor, b(q))
    transferred = apply(h, relative(b(q), cb))
    first = apply(relative_head(z, y, ca[:8]), relative(b(q), cb[:8]))
    incorrect = apply(h, relative(b(q), cb[::-1]))
    end = clock()
    slot.rollback()
    restored = np.array_equal(slot.predict(q), baseline)
    assert restored and np.array_equal(installed[:, 1], baseline[:, 1])
    truth = gold[:, 0]
    assert np.array_equal(truth, q[:, 0] + 0.6 * q[:, 1] > 0)
    # Illustration case is selected retrospectively, after all predictions freeze.
    candidates = np.flatnonzero(
        ((first[:, 0] > 0) != truth)
        & ((transferred[:, 0] > 0) == truth)
        & ((incorrect[:, 0] > 0) != truth)
    )
    i = int(candidates[0])
    profiles = np.stack(
        [relative(e(q[i : i + 1]), c)[0] for e, c in [(a, ca), (b, cb)]]
    )
    methods = dict(
        direct=raw,
        initial=first,
        anchor=transferred,
        reversed=incorrect,
        installed=installed,
        native=baseline,
        linear=apply(donor, apply(adapter(ca, cb, "linear"), b(q))),
    )
    report = dict(
        seed=seed,
        task="channel 0 plus 0.6 channel 1 above zero",
        codes=[a.centers.shape, b.centers.shape],
        offer=asdict(ticket),
        chosen=chosen,
        requests=records,
        screened=len(p),
        stop=log["stop"],
        state=state,
        validation=score(apply(h, relative(b(val), cb))[:, 0], labels[:, 0]),
        accuracies={k: score(value[:, 0], truth) for k, value in methods.items()},
        query=i,
        truth=bool(truth[i]),
        decisions={k: bool(value[i, 0] > 0) for k, value in methods.items()},
        similarities=profiles.tolist(),
        restored=restored,
        private_intact=True,
        ns=dict(
            education=ready - start,
            all_policies_including_shadow=fitted - ready,
            validate=validated - fitted,
            execution_and_controls=end - validated,
        ),
    )
    return report, [np.vstack([e(obs), e(q[i : i + 1])]) for e in (a, b)], profiles


def main(args):
    if not __debug__:
        raise SystemExit("enable assertions")
    cmd = args[0] if args else "explain"
    if (
        len(args) > 2
        or len(args) == 2
        and (
            cmd not in ("run", "review") or not re.fullmatch("[1-9][0-9]{0,4}", args[1])
        )
    ):
        raise SystemExit("knowledge COMMAND or run/review N")
    n = int(args[1]) if len(args) > 1 else 1
    if cmd == "run":
        return run(n)
    if cmd == "review":
        from k1_review import review

        result = review(n)
    elif cmd == "gallery":
        from k1_gallery import gallery

        result = gallery()
    else:
        modes = dict(
            anchors="chosen offer",
            compare="accuracies codes",
            align="similarities chosen",
            validate="validation state offer",
            investigate="requests stop screened",
            transfer="decisions truth state accuracies",
            explain="",
            rollback="restored private_intact state",
        )
        if cmd not in modes:
            raise SystemExit("unsupported knowledge command")
        report, _, _ = example()
        result = {k: report[k] for k in modes[cmd].split()} if modes[cmd] else report
    print(json.dumps(result, indent=2))
