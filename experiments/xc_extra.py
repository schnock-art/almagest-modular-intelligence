# SPDX-License-Identifier: MPL-2.0
"""Supplemental controls only. Original X1.1 estimands remain frozen."""

from collections import Counter
import json
import numpy as np
from xc_trial import rng, commission, run, Package, measure, evidence
from xc_world import worlds
from xc_witness import recover, D
from m314_store import BASE, encode, save, read, exclusive, digest, signature


def follow(n):
    hits = Counter()
    rows = []
    for name, t, base, w in worlds(n):
        order = [x for x in D if x != t]
        rng(n, "questions").shuffle(order)
        for mode in (
            "original",
            "permutation",
            "full",
            "conditional",
            "priced",
            "shared",
            "corrupt",
        ):
            hist = [w.count(i) for i in D]
            if mode == "shared":
                hist = [1] * 8
            if mode == "corrupt":
                hist = hist[1:] + hist[:1]
            for price in (1, 9):
                answer, consult, checks, reason = recover(
                    t,
                    base,
                    order,
                    w.__getitem__,
                    lambda: len(set(w)),
                    lambda: hist,
                    mode,
                    price,
                )
                key = mode + str(price)
                hits[key + ".correct"] += answer == w[t]
                hits[key + ".wrong"] += answer is not None and answer != w[t]
                hits[key + ".consult"] += consult
                hits[key + ".tokens"] += len(checks) + consult * price
                if name in ("familiar", "hidden"):
                    hits[key + ".paired"] += answer == w[t]
                rows.append([name, mode, price, answer, consult, checks, reason])
    return hits, rows


def long_windows():
    try:
        p = Package()
    except (OSError, AttributeError):
        p = None
    jobs = [commission(n, 20) for n in range(14000, 14008)]

    def service(mode):
        success = 0
        if mode == "assessment":
            for n in range(14000, 14008):
                for w in evidence(n).values():
                    success += w["trials"]["adequacy"]["answer"] == w["world"][w["t"]]
        else:
            for _ in range(16):
                for c in jobs:
                    mem = {} if mode == "retain" else None
                    for _ in range(6):
                        success += run(c, "local", mem)[0]["success"]
        return success

    run(jobs[0], "local")
    return [
        {
            k: measure(p, lambda: service(k))
            for k in rng(n, "windows").sample(["fresh", "retain", "assessment"], 3)
        }
        for n in range(4)
    ]


def supplement(number, execute=False):
    assert number.isdecimal() and 1 <= int(number) <= 999 and __debug__
    folder = BASE / "xc-extra" / number
    folder.mkdir(parents=True, exist_ok=True)
    key = digest(
        encode(
            signature(
                [
                    "experiments/xc_" + k + ".py"
                    for k in ("extra", "world", "witness", "evidence", "trial")
                ]
            )
        )
    )
    agg = Counter()
    differences = []
    with exclusive(folder / "lock"):
        for i in range(96):
            file = folder / f"{i}.bin"
            if execute and not file.exists():
                save(file, key + str(i), follow(16500 + i))
            v, rows = read(file, key + str(i))
            if not execute:
                assert json.loads(json.dumps(follow(16500 + i))) == [v, rows]
            agg.update(v)
            differences.append((v["full1.paired"] - v["original1.paired"]) / 2)
        energy = folder / "energy.bin"
        if execute and not energy.exists():
            save(energy, key, long_windows())
        windows = read(energy, key)
    boot = np.random.default_rng(11552).choice(differences, (10000, 96)).mean(axis=1)
    return dict(
        contrast=[
            float(np.mean(differences)),
            *np.quantile(boot, [0.025, 0.975]).tolist(),
        ],
        totals=agg,
        windows=windows,
    )


if __name__ == "__main__":
    import sys

    print(json.dumps(supplement(sys.argv[1], sys.argv[2:] == ["run"]), indent=2))
