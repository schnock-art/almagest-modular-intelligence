# SPDX-License-Identifier: MPL-2.0
import numpy as np
from lg4 import require


def vector(block):
    cases = block["cases"]
    require(len(cases) == 42)
    for c in cases:
        truth = c["truth"]
        require(len(truth) == c["n"])
        for mode, answers in c["predictions"].items():
            require(len(answers) == len(truth) and set(answers) <= set("01?"))
            failures = sum(x != y for x, y in zip(answers, truth))
            withheld = answers.count("?")
            require(
                c["results"][mode][:3]
                == [int(not failures), failures - withheld, withheld],
                "independent scoring",
            )
        if c["p"] == 5:
            require(truth == "01" * 32)
            for answers in c["predictions"].values():
                require(answers[::2] == answers[1::2], "distinguishable twin")
        if c["p"] == 3 and c["results"]["directed"][0]:
            require(sorted(c["selected"]) == [2, 3])

    def total(ps, m="directed", i=0, rate=None):
        return sum(
            c["results"][m][i]
            for c in cases
            if c["p"] in ps and (rate is None or rate == c["rate"])
        )

    both = [2, 3]
    hit = total(both)
    base = total(both, "prefix", 1)
    cost = total(both, "exhaustive", 3)
    t = block["timing"]
    return [
        total([0]),
        base - total(both, i=1),
        base,
        sum(c["results"]["directed"][2] > 0 for c in cases if c["p"] == 0),
        total([2]),
        total([3]),
        hit,
        *[
            total(both, m)
            for m in ("exhaustive", "feature", "tree", "prefix", "never", "frozen_tree")
        ],
        cost - total(both, i=3),
        cost,
        total([5], i=1),
        total([7], rate=0.1) - total([7], rate=0.001),
        t["full"][0] - t["selective"][0],
        t["full"][0],
        total([11]) - total([11], "retain"),
        t["warm"][-1],
        t["bare"][-1],
    ]


def estimate(data):
    a = data.mean(axis=0)
    return (
        np.array(
            [
                a[0] / 3,
                a[1] / a[2] if a[2] else np.nan,
                a[3] / 3,
                a[4] / 3,
                a[5] / 3,
                (a[6] - max(a[7:10])) / 6,
                a[13] / a[14],
                a[15] / 192,
                a[16] / 3,
                a[17] / a[18],
                a[19] / 3,
                np.median(data[:, 20]) / np.median(data[:, 21]) / 100,
                (a[6] - max(a[10:13])) / 6,
            ]
        )
        * 100
    )


def reduce_panel(blocks):
    data = np.asarray([vector(b) for b in blocks], float)
    point = estimate(data)
    rng = np.random.default_rng(37037)
    bounds = np.percentile(
        [estimate(data[rng.integers(len(data), size=len(data))]) for _ in range(2000)],
        [0.5, 99.5],
        axis=0,
    )
    out = {
        k: [float(point[i]), *bounds[:, i].tolist()] if np.isfinite(point[i]) else None
        for i, k in enumerate([f"F{n:02}" for n in range(1, 13)] + ["H2"])
    }
    cases = [c for b in blocks for c in b["cases"]]
    if data[:, 6].mean() < 5.4 or any(
        c["results"]["directed"][0] != c["results"]["exhaustive"][0]
        for c in cases
        if c["p"] in (2, 3)
    ):
        out["F07"] = None

    def stats(group):
        return {
            m: np.sum([c["results"][m] for c in group], axis=0).tolist()
            for m in cases[0]["results"]
        }

    return dict(
        by_domain={
            str(d): stats([c for c in cases if c["domain"] == d]) for d in range(3)
        },
        by_rate={
            str(rate): stats([c for c in cases if c["rate"] == rate])
            for rate in (0.1, 0.01, 0.001)
        },
        selected_p2={
            str(j): sum(
                c["p"] == 2 and c["selected"] == [j] and c["results"]["directed"][0]
                for c in cases
            )
            for j in (2, 3)
        },
        gates={
            h: bool(out[k] and out[k][1] > threshold and (h != "H1" or point[0] >= 90))
            for h, k, threshold in [
                ("H1", "F02", 20),
                ("H2", "H2", 20),
                ("H3", "F07", 10),
                ("H4", "F10", 10),
                ("H5", "F11", 10),
            ]
        },
        blocks=len(blocks),
        scores=out,
        populations={
            str(p): stats([c for c in cases if c["p"] == p]) for p in range(12)
        },
        cost_ns={
            m: np.percentile(
                [c["timing"][m] for c in cases if m in c["timing"]], [50, 95]
            ).tolist()
            for m in set().union(*(c["timing"] for c in cases))
        },
        lifetime_ns={
            m: np.median([b["timing"][m] for b in blocks], axis=0).tolist()
            for m in blocks[0]["timing"]
        },
        energy=None,
    )
