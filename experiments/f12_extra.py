"""Post-hoc sensitivity, conditional selection and controlled perturbations."""

import json, sys
from statistics import mean, median
from k1_core import setup, fit, sample, rng, relative, apply, np
from k1_port import adapter, relative_head
from f12_core import (
    valid,
    structure,
    pool,
    ART,
    draw,
    inspect,
    raster,
    grades,
    aggregate,
    Concept,
    Reading,
    Grade,
    METHODS,
)
from f12_gallery import continuum, bloom
from f12_trial import records
from f12_demo import comparison


def connection(seed):
    a, b, x, y, u, v, p = setup("meter", seed)
    ca, cb = a(p[:64]), b(p[:64])
    d = fit(a(x), y)
    h = relative_head(a(x), y, ca)

    def acc(z):
        q, t = z
        code = b(q)
        preds = (
            [apply(h, relative(code, cb))]
            + [apply(d, apply(adapter(ca, cb, m), code)) for m in ("linear", "ridge")]
            + [apply(fit(b(u), v), code)]
        )
        return np.array([np.mean((pred[:, 0] > 0) == t[:, 0]) for pred in preds])

    q, t = sample("meter", rng(seed, "validation"), 128)
    val = acc((q, t))
    low = acc((q[q[:, 0] < 0], t[q[:, 0] < 0]))
    high = acc((q[q[:, 0] >= 0], t[q[:, 0] >= 0]))
    soft = [
        aggregate([Grade(float(a)), Grade(float(b))], "product").value
        for a, b in zip(low, high)
    ]
    z, w = sample("meter", rng(seed, "check"), 256)
    test = acc((z, w))
    shift = acc((z * 2, w))

    def pick(s):
        i = max(range(3), key=lambda i: s[i])
        return i if val[i] >= 0.85 else 3

    ids = [pick(val), pick(soft), 2, 3]
    return [
        test[ids].tolist(),
        shift[ids].tolist(),
        int(ids[0] != ids[1]),
        int(val[ids[0]] >= 0.9 and shift[ids[0]] < 0.85),
    ]


def paths():
    out = []
    for seed in range(2400300, 2400308):
        for mode in (True, False):
            path = continuum(seed, mode)
            from m314_store import digest

            for i in reversed(range(13)):
                assert digest(bloom(seed, i / 6, mode)[0]) == path[i]["signature"]
            y = [r["regularity"] for r in path]
            picks = [
                min(range(13), key=lambda j: abs(y[j] - level))
                for level in (0.8, 0.5, 0.2)
            ]
            out.append(
                dict(
                    coherent=mode,
                    seed=seed,
                    levels=y,
                    first_loss=next(
                        (i for i, r in enumerate(path) if not r["contained"]), None
                    ),
                    increases=sum(b > a + 1e-6 for a, b in zip(y, y[1:])),
                    picks=picks,
                    errors=[
                        abs(y[j] - level) for j, level in zip(picks, (0.8, 0.5, 0.2))
                    ],
                    distance=[r["distance"] for r in path],
                    offset=[r["offset"] for r in path],
                )
            )
    return out


def perturbed():
    out = {}
    for restrict in (True, False):
        for strength in (0, 0.25, 0.5, 0.75, 1, 1.5):
            vals = []
            forms = set()
            for seed in range(2500000, 2500048):
                u = next(pool(seed, "random"))
                p = tuple(
                    max(0, min(1, v + (x - 0.5) * strength))
                    if not restrict or i == 3
                    else v
                    for i, (v, x) in enumerate(zip(ART, u))
                )
                ok = valid(5, p)
                passed = ok and inspect(raster(draw(5, p)), 5)[0]
                if ok:
                    forms.add(structure(5, p))
                vals.append(
                    [
                        ok,
                        passed,
                        aggregate(grades(p, ART), "product").value,
                        structure(5, p) == structure(5, ART),
                        float(np.linalg.norm(np.subtract(ART, p))),
                    ]
                )
            out[str((restrict, strength))] = [
                len(forms),
                *np.mean(vals, axis=0).tolist(),
            ]
    return out


def matched(rows):
    from time import perf_counter_ns
    from f12_core import rng

    results = {m: [] for m in METHODS}
    for r in rows:
        order = METHODS.copy()
        rng(r["seed"], "timed").shuffle(order)
        for m in order:
            seen = set()
            count = 0
            start = perf_counter_ns()
            for p in pool(r["seed"], m):
                form = structure(r["n"], p) if valid(r["n"], p) else None
                if perf_counter_ns() - start > 300000:
                    break
                count += 1
                if form:
                    seen.add(form)
            results[m].append([count, len(seen)])
    return {m: np.mean(v, axis=0).tolist() for m, v in results.items()}


def probe(n):
    _, rows = records(n)
    stats = {}
    for m in METHODS:
        counts = []
        hits = []
        first = []
        time_matched = []
        for r in rows:
            ps = list(pool(r["seed"], m))
            n = r["n"]
            ids = [i for i, p in enumerate(ps) if valid(n, p)]
            size = min(64, int(160000 * 64 / r["ns"][m]))
            time_matched.append(len({structure(n, ps[i]) for i in ids if i < size}))
            # Direct geometry anticipates deliveries. Measure its failures on the registered random arm.
            predicted = [
                i
                for i in ids
                if np.hypot(ps[i][0] - 0.5, ps[i][1] - 0.5) <= 25 / 120
                and 55 <= 28 + 66 * ps[i][2] <= 78
            ]
            counts.append(len(predicted))
            first.append(min(predicted, default=64) + 1)
            if predicted:
                hits.append(inspect(raster(draw(n, ps[predicted[0]])), n)[0])
        stats[m] = [sum(counts), sum(hits), median(first), mean(time_matched)]
    q = [connection(i) for i in range(2600000, 2600032)]
    local = [8, 10, 12]
    global_ = [40, 50, 60]

    def scales(a):
        return [
            Concept("small", "size", "px", "local", 2 * s)
            .evaluate(Reading(12, 0, "px", "local", "observed"))[0]
            .value
            for s in (mean(a), median(a))
        ]

    return dict(
        context=[scales(a) for a in (local, global_, [8, 10, 1000])],
        operators=comparison(),
        paths=paths(),
        perturbed=perturbed(),
        methods=stats,
        matched=matched(rows),
        connection=[np.mean([v[j] for v in q], axis=0).tolist() for j in range(4)],
    )


if __name__ == "__main__":
    print(json.dumps(probe(int(sys.argv[1]))))
