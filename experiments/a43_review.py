"""Aggregate paired forecasts. No evaluation labels enter search."""

import numpy as np
from statistics import median
from a43_trial import records, MODES, search, start
from a43_learn import bit, grammar, SPACE, execute, first
from a43_world import rng


def history():
    # IDs, positions, lineage, edge set and measured output are independently observable.
    parts = tuple(range(5))

    def state(k):
        return tuple(i + 5 if i < k else i for i in parts)

    chain = tuple((i, i + 1) for i in range(4))
    return [
        (
            state(k),
            k == 0 or k >= 4,
            True,
            chain if k != 3 else chain[:-1],
            5 if k != 2 else 4,
        )
        for k in range(6)
    ] + [
        (state(5), True, False, chain, 5),
        (parts, True, False, chain, 5),
        (state(5), False, False, (), 5),
    ]


def identity():
    totals = np.zeros((5, 2), dtype=int)
    for seed in range(3800000, 3800032):
        roles = rng(seed, "slots").sample(range(7), 7)
        codes = []
        for j in range(5):
            y = [bit(x, roles[j]) for x in SPACE]
            ini, q, _, val, _ = start(seed + 100 * j, y, roles[6])
            m, _ = search(ini, q, y.__getitem__, "split")
            assert m.bit_count() == 1
            code = grammar()[0][first(m)]
            assert all(execute(code, x) == y[x] for x in val)
            codes.append(code)
        for ids, shape, lineage, edges, out in history():
            obs = [
                set(ids) == set(range(5)),
                shape,
                out == 5,
                lineage,
                len(edges) == 4,
                ids[0] == 0,
                out >= 4,
            ]
            x = sum(int(v) << i for i, v in zip(roles, obs))
            ref = [
                ids == tuple(range(5)),
                shape,
                out == 5,
                lineage,
                edges == history()[0][3],
            ]
            for j in range(5):
                totals[j] += [
                    execute(codes[j], x) == ref[j],
                    execute(codes[0], x) == ref[j],
                ]
    return totals.tolist()


def review(n):
    key, rows = records(n)
    s = np.random.default_rng(3700000)

    def ci(data):
        a = np.array(data, dtype=float).reshape(-1, 16)
        boot = sum(
            group[s.integers(16, size=(10000, 16))].mean(axis=1) for group in a
        ) / len(a)
        return [float(a.mean()), *np.quantile(boot, [0.00625, 0.99375]).tolist()]

    main = [r["modes"] for r in rows if r["level"] < 7]
    joint = [r["modes"] for r in rows if 3 <= r["level"] <= 6]
    bad = [r for r in rows if r["level"] == 7]

    def stats(ms, op):
        vals = [m[op] for m in ms]
        return dict(
            **{
                k: sum(v[k] for v in vals)
                for k in ("exact7", "exact16", "used", "influence", "consensus")
            },
            **{
                k: np.sum([v[k] for v in vals], axis=0).tolist()
                for k in ("forced", "unique", "validated")
            },
            ns=median(v["ns"] for v in vals),
            refutations=sum(
                y != guess for v in vals for _, _, guess, y, *_ in v["log"]
            ),
        )

    def delta(ms, a, b, k):
        return ci([int(m[a][k]) - int(m[b][k]) for m in ms])

    def cross(k):
        t = [r[k] for r in rows if k in r]
        return dict(
            mapped=sum(v["mapped"] is not None for v in t),
            counts=np.sum([v["counts"] for v in t], axis=0).tolist(),
            scores=np.sum([v["scores"] for v in t], axis=0).tolist(),
            ns=np.median([v["ns"] for v in t], axis=0).tolist(),
        )

    full = {op: stats(main, op) for op in MODES}
    return dict(
        key=key,
        main=full,
        interactions={op: stats(joint, op) for op in MODES},
        levels=[
            stats([r["modes"] for r in rows if r["level"] == l], "split")
            for l in range(8)
        ],
        F01=sum(r["modes"]["split"]["exact16"] for r in rows if r["level"] == 0),
        F02=delta(main, "split", "passive", "influence"),
        F03=delta(main, "random", "split", "used"),
        F04=delta(joint, "pair", "single", "exact16"),
        F05=[full["split"]["validated"][3] - full["split"]["validated"][2], 0],
        F06=full["split"]["validated"],
        F07=np.sum(
            np.array([r["errors"] for r in rows if "errors" in r]) <= 0.005, axis=0
        ).tolist(),
        F08=ci(
            [
                r["good"]["counts"][1] - r["good"]["counts"][0]
                for r in rows
                if "good" in r
            ]
        ),
        good=cross("good"),
        bad=cross("bad"),
        F11=identity(),
        F12=stats([r["modes"] for r in bad], "split"),
        shuffled_pass=sum(r["noise"][1] for r in bad),
        biased_min=min(r["biased"] for r in rows),
    )
