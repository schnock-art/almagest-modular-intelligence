"""Compact calibration tables. Transfer only read-only sufficient statistics."""

from collections import defaultdict
from j_garden import proposals, frozen, preview, now

HISTORIES = ["broad", "native", "small", "wave", "irrelevant", "empty"]


def keys(p):
    coarse = str(int(p["valid"]))
    return [
        "base",
        coarse,
        coarse + str(int(p["small"])),
        "".join(str(int(p[k])) for k in ("valid", "small", "exposed", "wide", "safe")),
    ]


def train(samples):
    models = {}
    for h in HISTORIES:
        bins = defaultdict(lambda: [0, 0])
        roots = set()
        for g, p, y in samples:
            if (
                h == "empty"
                or h == "wave"
                and g["design"] != "wave"
                or h in ("native", "small")
                and g["condition"] != h
            ):
                continue
            if g["id"] in roots:
                raise ValueError("repeated support")
            roots.add(g["id"])
            for key in keys(p):
                bins[key][0] += int(y if h != "irrelevant" else g["seed"] % 2)
                bins[key][1] += 1
        models[h] = dict(bins)
    return models


def prob(model, p):
    q = 0.95 if p["valid"] else 0.05
    for k in keys(p)[1:]:
        a, n = model.get(k, [0, 0])
        q = (a + 5 * q) / (n + 5)
    return q


def scores(models, p):
    bins = models["broad"]

    def empirical(k):
        a, n = bins.get(k, [0, 0])
        return (a + 1) / (n + 2)

    return dict(
        base=empirical("base"),
        raw=float(p["valid"]),
        analytical=0.9 if p["safe"] else 0.1,
        frequency=empirical(keys(p)[1]),
        **{h: prob(m, p) for h, m in models.items()},
    )


def allocate(g, model, method, limit=8, record=False):
    start = now()
    source = proposals(g, limit)
    cs = []
    ps = []
    probs = []
    overhead = 0
    for c in source:
        cs.append(c)
        if method == "frozen":
            continue
        p = preview(g, c)
        ps.append(p)
        t = now()
        q = prob(model, p)
        probs.append(q)
        stop = method == "adaptive" and q >= 0.8 or method == "early" and p["valid"]
        overhead += now() - t
        if stop:
            break
    t = now()
    if method == "frozen":
        i = frozen(g, cs)
    elif method == "adaptive":
        i = max(range(len(ps)), key=lambda j: (probs[j], ps[j]["observables"]["area"]))
    else:
        i = max(
            range(len(ps)), key=lambda j: (ps[j]["valid"], ps[j]["observables"]["area"])
        )
    overhead += now() - t
    out = dict(
        index=i,
        n=len(cs),
        simulations=len(ps),
        controller_ns=overhead,
        ns=now() - start,
    )
    if record:
        out.update(candidates=cs, predictions=ps, confidence=probs)
    return out, cs[i]
