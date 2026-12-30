# SPDX-License-Identifier: MPL-2.0
"""Two possible bindings, fixed order, synthetic public observations and private scoring."""

from random import Random
from math import hypot
from collections import Counter
from time import perf_counter_ns as clock
from f12_core import Concept, Reading
from analog import Scene, mapping
from lc_extra import shortcut
from lb_cache import stream, service
from rc_cost import stream as stream_state
from rc_state import instructions, history
from lb_follow import verify_members

CHANNELS = "arithmetic units logic geometry graph perception context experience analogy grade counterfactual invariant clarification role obligation".split()
CONDITIONS = "clean misleading missing stale contradictory shared blind".split()


def specimen(channel, valid, n):
    if channel == "arithmetic":
        return [n * 3 + (0 if valid else 1), 3]
    if channel == "units":
        return [n * 100, "cm" if valid else "s"]
    if channel == "logic":
        return [True, not valid]
    if channel == "geometry":
        return [3 * n, 4 * n if valid else 5 * n]
    if channel == "graph":
        return [(0, 1), (1, 2) if valid else (2, 1)]
    if channel == "perception":
        return ["valves", "flowers"], [0] if valid else [1]
    if channel == "context":
        return ["amber", "teal", "teal" if valid else "ivory"]
    if channel == "experience":
        return {"source": "station", "revision": n if valid else n - 1}
    if channel == "analogy":
        return ((2, 1, 2), (1, 0, 2) if valid else (2, 0, 2))
    if channel == "grade":
        return n if valid else n * 3
    if channel == "counterfactual":
        return [n, n + 1 if valid else n]
    if channel == "invariant":
        return [n, 2 * n, 3 * n if valid else n]
    if channel == "clarification":
        return "cool" if valid else "warm"
    if channel == "role":
        return dict(selected="blue", protected="red" if valid else "blue")
    if channel == "obligation":
        return ["count", "privacy"] if valid else ["count"]
    raise ValueError(channel)


def witness(k, x, n):
    if k == "arithmetic":
        return x[0] % x[1] == 0
    if k == "units":
        return x[1] == "cm" and x[0] == n * 100
    if k == "logic":
        return x[0] and not x[1]
    if k == "geometry":
        return hypot(*x) == 5 * n
    if k == "graph":
        return any(a == 0 and (b, 2) in x for a, b in x)
    if k == "perception":
        return verify_members(dict(kinds=x[0], objects=[0, 1], complete=True), x[1])
    if k == "context":
        return x[-1] == x[-2]
    if k == "experience":
        return x["source"] == "station" and x["revision"] == n
    if k == "analogy":
        s = Scene(0, (0,) * 3, ((0, 1, 2), (1, 2, 2)), False, 2)
        target = Scene(2, (0,) * 3, tuple(x), False, 2)
        fits, _, cut = mapping(s, target, "spread")
        return bool(fits) and not cut
    if k == "grade":
        return (
            Concept("near", "distance", "m", "garden", 2 * n)
            .evaluate(Reading(x, 0, "m", "garden", "fixture"))[0]
            .value
            >= 0.5
        )
    if k == "counterfactual":
        return x[1] - x[0] == 1
    if k == "invariant":
        return len(set(x)) == 3 and sum(x) == 6 * n
    if k == "clarification":
        return x == "cool"
    if k == "role":
        return x["selected"] != x["protected"]
    if k == "obligation":
        return {"count", "privacy"} <= set(x)
    raise ValueError(k)


def scene(seed, k, kind):
    rng = Random(f"ld/{seed}/{k}")
    target = rng.randrange(2)
    n = rng.randrange(2, 100)
    readings = [
        specimen(k, (i == target) ^ (kind == "misleading"), n) for i in range(2)
    ]
    if kind == "contradictory":
        readings = [specimen(k, True, n)] * 2
    if kind in ("missing", "shared"):
        readings = None
    if kind == "blind":
        readings = [specimen(k, True, n)] * 2
    values = [n, n if kind in ("shared", "blind") else n + 1]
    public = dict(
        text="Use the compatible binding.",
        channel=k,
        values=values,
        observations=readings,
        n=n,
        version=0 if kind == "stale" else 1,
    )
    return public, target, None if kind == "blind" else values[target]


def solve(w, mode):
    if mode == "language":
        return 0, None, 0
    if mode == "post":
        return 0, w["values"][0], 0
    if mode != "no_version" and w["version"] != 1:
        return None, None, 0
    keep = [0, 1]
    queries = 0
    if w["observations"] and mode != "remove":
        if w["channel"] == "clarification":
            q = dict(
                complete=True,
                evidence=[],
                goal=w["values"],
                questions=[
                    dict(
                        name="temperature",
                        values=w["observations"],
                        cost=1,
                        private=False,
                    )
                ],
            )
            if shortcut(q)[2]:
                queries += 1
            else:
                return None, w["values"][0] if len(set(w["values"])) == 1 else None, 0
        keep = [
            i
            for i, v in enumerate(w["observations"])
            if witness(w["channel"], v, w["n"])
        ]
    if len(keep) == 1:
        return keep[0], w["values"][keep[0]], queries
    return None, w["values"][0] if len(set(w["values"])) == 1 else None, queries


def cases(seed):
    for k in CHANNELS:
        for condition in CONDITIONS:
            w, y, v = scene(seed, k, condition)
            for mode in ("language", "post", "remove", "no_version", "pre", "iterate"):
                start = clock()
                selected, out, queries = solve(w, mode)
                if mode == "iterate" and out is None:
                    # Additional observation costs one. It never replaces an apparently adequate answer.
                    new = scene(seed, k, "clean")[0]
                    selected, out, _ = solve(new, "pre")
                    queries += 1
                dt = clock() - start
                yield (
                    k,
                    condition,
                    mode,
                    dict(
                        semantic=int(selected == y and v is not None),
                        ok=int(out is not None and out == v),
                        wrong=int(out is not None and out != v),
                        holds=int(out is None),
                        questions=queries,
                        ns=dt,
                    ),
                )


def aggregate(base, count):
    totals = {}
    contrasts = []
    for seed in range(base, base + count):
        gain = 0
        for k, c, m, row in cases(seed):
            for key in (c + "_" + m, k + "_" + c + "_" + m if c == "clean" else None):
                if key:
                    totals.setdefault(key, Counter()).update(row)
            if c == "clean":
                gain += row["semantic"] * ((m == "pre") - (m == "language"))
        contrasts.append(gain)
    return dict(totals=totals, gains=contrasts)


def controls():
    result = Counter()
    for n in range(760000, 760008):
        lines = instructions(n, 0)
        assert history(lines) == stream_state(lines)
        data = stream(n, 16)
        for m in ("current", "selective"):
            row = service(*data, m)
            result[m] += row["correct"]
    return result
