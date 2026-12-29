# SPDX-License-Identifier: MPL-2.0
"""Evaluator and role-separated streams."""

from random import Random
from time import perf_counter_ns as clock
from xc_evidence import D, exchange, assess, resolve


def rng(n, name):
    return Random(f"X11/{name}/{n}")


def worlds(n):
    r = rng(n, "coordinates")
    t, a, b, c = r.sample(D, 4)
    mask = r.choice([1, 2, 3, 4, 5, 6, 7])
    shift = r.randrange(1, 8)
    rules = dict(
        familiar=lambda x: x,
        unfamiliar=lambda x: b if x == a else a if x == b else x,
        mirror=lambda x: (t + t + 3 - x) % 8,
        origin=lambda x: (x + shift) % 8,
        convention=lambda x: (2 * t + 1 - x) % 8,
        rare=lambda x: a if x == t else t if x == a else x,
        omitted=lambda x: x ^ mask,
        hidden=lambda x: c if x == t else x,
    )
    if n >= 14000:
        rules["interaction"] = lambda x: ((x ^ mask) + shift) % 8
    for name, fn in rules.items():
        yield name, t, (D, exchange(a, b)), tuple(map(fn, D))


def evidence(n):
    data = {}
    for name, t, base, world in worlds(n):
        allowed = [x for x in D if x != t]
        rng(n, "questions").shuffle(allowed)

        def read(x):
            assert x != t
            return world[x]

        trials = {}
        for mode in (
            "ordinary",
            "confidence",
            "periodic",
            "random",
            "guard",
            "target",
            "adequacy",
        ):
            started = clock()
            trials[mode] = assess(
                t, base, read, mode, allowed if mode != "guard" else sorted(allowed)
            )
            trials[mode]["ns"] = clock() - started
        data[name] = dict(
            t=t,
            world=world,
            base=base,
            trials=trials,
            detectable=all(any(m[x] != world[x] for x in allowed) for m in base),
        )
    return data


def twins(n):
    rows = []
    for mode in ("local", "always", "random", "directed"):
        for kind in ("present", "sensor", "alternative", "peer", "sealed", "redundant"):
            for y in (0, 1):
                init = [("existing", y)] if kind in ("present", "redundant") else []
                channel = "peer" if kind == "redundant" else kind
                signals = (y, y) if channel in ("peer", "sensor", "alternative") else ()
                ans, call, trace = resolve(
                    init, channel, signals, None, mode, rng(n, "coin").getrandbits(1)
                )
                rows.append([mode, kind, y, ans, call, trace])
    return rows


def groups(n):
    y = rng(n, "binary").randrange(2)
    check = y if rng(n, "witness").random() < 0.5 else None
    errors = [int(rng(n, "history" + str(j)).random() < 0.35) for j in range(2)]
    out = []
    for j in (0, 1):
        pair = (y ^ errors[0], y ^ errors[j])
        a, _, _ = resolve([], "peer", pair, check, "directed", 0)
        out.append([y, check, pair, a])
    return out
