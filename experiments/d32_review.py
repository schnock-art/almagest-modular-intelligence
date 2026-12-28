"""Whole-block inference and trace-only attribution."""

import numpy as np
import d32_trial as t
from statistics import mean, median


def classification(blocks):
    def vec(b, d, k, m="free"):
        a = blocks[b][d][k][m]["first"]
        return np.array([a[x] for x in ("actual", "confidence", "revision")])

    out = {}
    for width in (1, 3):
        rng = t.stream(732000 + width, "ties")

        def nearest(x, pool):
            return min(
                (np.linalg.norm((x - y)[:width]), rng.random(), label)
                for label, y in pool
            )[2]

        schools = []
        for shuffled in (False, True):
            train = [
                (k, [vec(i, d, k) for d in t.DOMS]) for i in range(24) for k in "AW"
            ]
            labels = [k for k, _ in train]
            if shuffled:
                rng.shuffle(labels)
            centres = [
                (
                    k,
                    np.mean(
                        [
                            v
                            for label, (_, vs) in zip(labels, train)
                            if label == k
                            for v in vs
                        ],
                        axis=0,
                    ),
                )
                for k in "AW"
            ]
            schools.append(
                mean(
                    nearest(vec(i, d, k), centres) == k
                    for i in range(24, 48)
                    for d in t.DOMS
                    for k in "AW"
                )
            )
        within = {}
        for m in ("free", "keep", "full", "reset", "shuffle"):
            hits = []
            for k in "AW":
                for j in range(0, 48, 8):
                    ids = list(range(j, j + 8))
                    labels = ids.copy()
                    if m == "shuffle":
                        rng.shuffle(labels)
                    pool = [(label, vec(i, "art", k)) for i, label in zip(ids, labels)]
                    for i in ids:
                        hits.append(
                            nearest(
                                vec(i, "measure", k, "free" if m == "shuffle" else m),
                                pool,
                            )
                            == i
                        )
            within[m] = mean(hits)
        out[str(width)] = dict(school=schools, individual=within)
    return out


def review(n):
    pin = t.pin()
    raw = [t.read(t.path(n, i), pin) for i in range(48)]
    blocks = [r["data"] for r in raw]
    rows = [b[d] for b in blocks for d in t.DOMS]

    def select(x, k, m):
        return x[k]["long"][m[1:]]["release"] if m.startswith("@") else x[k][m]

    def val(x, k, m="free", w="whole", f="actual"):
        return select(x, k, m)[w][f]

    def avg(k, m="free", w="whole"):
        return mean(val(x, k, m, w) for x in rows)

    def ratio(x, y):
        return x / y if y else None

    def diff(x, m, w):
        return val(x, "W", m, w) - val(x, "A", m, w)

    def mixed(x):
        return mean(
            val(x, k, m, "whole", "success") * weight
            for m in t.CELLS
            for k, weight in zip("RAW", [3, -1.5, -1.5])
        )

    rng = np.random.default_rng(733000)
    idx = rng.integers(48, size=(10000, 48))
    ci = {}
    for name, fn in [
        ("F01", lambda x: diff(x, "free", "whole")),
        ("F05", lambda x: diff(x, "short", "first")),
        ("F07", lambda x: diff(x, "own", "late")),
        ("F12", mixed),
    ]:
        z = np.array([fn(x) for x in rows]).reshape(48, 2).mean(axis=1)
        ci[name] = [z.mean(), *np.quantile(z[idx].mean(axis=1), [0.00625, 0.99375])]
    a, w = avg("A"), avg("W")
    delay = [median(x[k]["free"]["delay"] for x in rows) for k in "AW"]
    long = {}
    for s in ("2", "10"):
        long[s] = {
            k: [
                mean(x[k]["long"][s][f] for x in rows)
                for f in ("first", "late", "actual")
            ]
            for k in "AWE"
        }
    first, last = [mean(v["W"][i] - v["A"][i] for v in long.values()) for i in range(2)]
    # Both histories map to the same stock replay. Recompute both paths
    # explicitly for the reset contrast and require the archived stock values.
    resets = []
    for b, block in enumerate(blocks):
        for j, d in enumerate(t.DOMS):
            for s in (2, 10):
                seed = 800000 + b * 1000 + j * 400 + 102
                wishes = []
                for _ in "AW":
                    agent = t.Agent(d, "adaptive", 512 * s + 1, seed, t.BASE)
                    ref = [0] * 3 if d == "art" else [[0, 40, 90]] * 3
                    for i in range(512 * s + 1):
                        if i > 512 * s - 128:
                            wishes.append(int(agent.request(i, "warm")))
                        if i % s == 0:
                            agent.update(i, ref)
                pair = [mean(wishes[:128]), mean(wishes[128:])]
                assert pair == [block[d]["E"]["long"][str(s)]["late"]] * 2
                resets.append(pair[1] - pair[0])
    reset = mean(resets)
    errors = []
    for x in rows:
        gap = x["W"]["history"][0] - x["A"]["history"][0]
        if gap:
            for s in (2, 10):
                for i in range(10):

                    def track(k):
                        return x[k]["long"][str(s)]["track"][i]

                    y = (track("W") - track("A")) / gap

                    def pred(r):
                        return 0.98 ** ((i + 1) * 100 // r)

                    errors.append([abs(y - pred(s)), abs(y - (pred(2) + pred(10)) / 2)])
    start = avg("A", "keep", "first")

    def summaries(group):
        return {
            k: {
                m: [
                    [
                        round(mean(select(x, k, m)[u][f] for x in group), 7)
                        for f in (
                            "actual",
                            "desired",
                            "accepted",
                            "success",
                            "confidence",
                            "brier",
                            "revision",
                            "floor",
                        )
                    ]
                    for u in ("first", "late", "whole")
                ]
                for m in list(
                    y for y in rows[0][k] if y not in ("history", "record", "long")
                )
                + (["@2", "@10"] if k in "AWE" else [])
            }
            for k in "AWRP"
        }

    meters = [r["meter"] for r in raw]
    return dict(
        pin=pin,
        blocks=len(blocks),
        ci=ci,
        F01=[a, w, ratio(abs(a - w), min(a, w))],
        F02=delay + [ratio(*delay)],
        censored=[sum(x[k]["free"]["censored"] for x in rows) for k in "AW"],
        common=long,
        F03=[first, last, first - last, ratio(first - last, first)],
        F04=[first, reset, first - reset, ratio(first - reset, first)],
        F06=max(abs(diff(x, "reset", "first")) for x in rows),
        F08=[len(errors), *np.mean(errors, axis=0)],
        F09=ratio(
            avg("A", "counts", "first") - start, avg("W", "keep", "first") - start
        ),
        attribution=classification(blocks),
        simulation={
            f: sum(m[f] for m in meters)
            if all(m[f] is not None for m in meters)
            else None
            for f in ("ns", "cpu", "pkg")
        },
        peak=max(m["peak"] for m in meters),
        means=summaries(rows),
        domains={d: summaries([b[d] for b in blocks]) for d in t.DOMS},
    )
