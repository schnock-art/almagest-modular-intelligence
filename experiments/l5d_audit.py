# SPDX-License-Identifier: MPL-2.0
"""Reconstruct fixed and disagreement endpoints without reader or selector imports."""

from random import Random
from math import isfinite
from lg4 import require


def audit(key, i, row):
    require(all(isfinite(x) for x in row.values()), "nonfinite")
    r = Random(key)
    history_seed = r.getrandbits(64)
    r = Random(f"clarify/{key}")
    candidates = r.sample(range(16), r.choice([2, 2, 3, 4, 5]))
    target = r.choice(candidates)
    r.randrange(4)
    lost = r.random() < 0.2
    groups = [{x for x in candidates if x & mask} for mask in (1, 2, 4, 8)]
    for axis, group in enumerate(groups):
        require(row[f"unnecessary{axis}"] == (len(group) in (0, len(candidates))))
        require(row[f"avoidable{axis}"] == 0)
    for route in ("given", "read"):
        pool = set(candidates)
        if route == "read" and lost:
            pool.difference_update(candidates[:2])
        if route == "read":
            require(row["proposed"] == (target in pool))
        parts = [group & pool for group in groups]
        best = min(range(4), key=lambda j: abs(len(pool) - 2 * len(parts[j])))
        for method, j in [(f"fixed{k}", k) for k in range(4)] + [("split", best)]:
            left = parts[j] if target in groups[j] else pool - parts[j]
            if len(pool) < 2:
                left = pool
            base = route + "." + method
            require(row[base] == (left == {target}), "selection")
            require(row[base + ".wrong"] == (len(left) == 1 and target not in left))
            require(row[base + ".open"] == (len(left) != 1))
    require(row["F11"] == row["complete16"] - row["complete128"])
    require(row["F12"] == 1 - row["incNs"] / row["fullNs"])
    require(row["F09"] == row["graph"])
    for n in (16, 32, 64, 128, 256):
        stream = Random(history_seed)
        stream.sample(range(4), 2)
        distance = n - stream.randrange(n - 2)
        for k in (1, 4, 8, 12, 256):
            require(
                row[f"window{k}.{n}"] == (k >= distance),
                "original absent or overwritten",
            )
