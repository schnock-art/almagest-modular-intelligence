# SPDX-License-Identifier: MPL-2.0
"""Finite interpretation sets. The selector sees neither speaker nor answer."""

from collections import Counter, defaultdict
from math import log2
from random import Random

ADAPT = ("gain", "error", "net", "consequence")
SIMPLE = ("fixed", "direct", "cheap")
POLICIES = (
    ADAPT
    + SIMPLE
    + (
        "random",
        "entropy",
        "never",
        "always",
        "first",
        "linguistic",
        "historical",
        "refuse",
    )
)


def partitions(table, ids):
    bins = defaultdict(list)
    for i in ids:
        bins[table[i]].append(i)
    return bins


def profile(world):
    ids = [
        i
        for i in range(len(world["goal"]))
        if all(i in allowed for allowed in world["evidence"])
    ]
    return ids, partitions(world["goal"], ids)


def options(world, ids, price):
    y = world["goal"]
    base = max(Counter(y[i] for i in ids).values())
    out = []
    for q in world["questions"]:
        if q["private"]:
            continue
        groups = partitions(q["values"], ids)
        if len(groups) < 2:
            continue
        entropy = sum(len(g) * log2(len(ids) / len(g)) for g in groups.values()) / len(
            ids
        )
        hist = [Counter(y[i] for i in g) for g in groups.values()]
        gain = (sum(max(h.values()) for h in hist) - base) / len(ids)
        solved = sum(sum(h.values()) for h in hist if len(h) == 1) / len(ids)
        r = q["reliability"]
        out.append(
            dict(
                name=q["name"],
                entropy=entropy,
                gain=entropy * r,
                error=gain * r,
                consequence=solved * r,
                net=gain * r - price * q["cost"],
                cost=q["cost"],
                direct=q["direct"],
                outcomes=[sorted(h) for h in hist],
            )
        )
    return out


def plan(world, method, seed, price=0.05):
    ids, groups = profile(world)
    if not world["complete"] or not ids or method == "refuse":
        return ids, None, None
    if method in ("first", "historical", "linguistic"):
        i = ids[0] if method == "first" else max(ids, key=world[method].__getitem__)
        return [i], world["goal"][i], None
    if len(groups) == 1 and (method != "always" or len(ids) == 1):
        return ids, next(iter(groups)), None
    if method == "never":
        return ids, None, None
    if method in ("direct", "fixed", "cheap", "random", "always"):
        qs = [
            q
            for q in world["questions"]
            if not q["private"] and len({q["values"][i] for i in ids}) > 1
        ]
        if not qs:
            return ids, None, None
        if method == "random":
            q = Random(seed).choice(qs)
        elif method == "cheap":
            q = min(qs, key=lambda q: q["cost"])
        elif method == "direct":
            q = next((q for q in qs if q["direct"]), qs[0])
        else:
            q = qs[0]
    else:
        choices = options(world, ids, price)
        if not choices:
            return ids, None, None
        q = max(choices, key=lambda v: v[method])
        if method == "net" and q["net"] <= 0:
            return ids, None, None
    return ids, None, q["name"]


def revise(world, ids, question, reply):
    q = next(
        q for q in world["questions"] if q["name"] == question and not q["private"]
    )
    if reply[0] not in ("answer", "correction", "revision", "indirect"):
        return ids, None
    left = [i for i in ids if q["values"][i] == reply[1]]
    ys = {world["goal"][i] for i in left}
    return left or ids, next(iter(ys)) if len(ys) == 1 else None
