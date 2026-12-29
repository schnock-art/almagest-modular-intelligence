# SPDX-License-Identifier: MPL-2.0
"""Crossed reachability interventions. Synthetic proposals only."""

from collections import Counter
from itertools import product, combinations, permutations
import json
from analog import Scene, acquire, mapping, validate
from fractions import Fraction

DIAMOND = ((0, 1), (0, 2), (1, 3), (2, 3))
SOURCE = Scene(0, (0,) * 4, tuple((a, b, 2) for a, b in DIAMOND), False, 2)
CHOICE = DIAMOND[:-1]
CONDITIONS = "base reversal capacity protected sink count missing compilation".split()


def solve(edges, root, targets, locks):
    for size in range(len(edges) + 1):
        solutions = set()
        for plan in combinations(sorted(edges), size):
            if not locks.issubset(plan):
                continue
            visited = {root}
            for _ in range(3):
                visited.update([b for a, b in plan if a in visited])
            if targets <= visited:
                solutions.add(frozenset(plan))
        if solutions:
            return solutions
    return set()


def oracle(scene, targets, locks):
    # Enumerate simple paths from raw data then minimise their union.
    arcs = {
        (v, u) if scene.reverse else (u, v)
        for u, v, c in scene.arcs
        if c >= scene.limit
    }
    choices = []
    for end in targets:
        paths = []
        for k in range(3):
            for via in permutations(set(range(4)) - {scene.root, end}, k):
                path = set(zip((scene.root, *via), (*via, end)))
                if path <= arcs:
                    paths.append(path)
        choices.append(paths)
    plans = {frozenset(locks.union(*p)) for p in product(*choices)}
    return {p for p in plans if len(p) == min(map(len, plans))}


def case(phrase, noun, renamed, reverse, cycle, converted, condition):
    f = [2, 3, 1, 0] if renamed else list(range(4))
    instruction = f"{phrase} {noun}"
    text = (
        instruction
        + " "
        + dict(
            sink="to the fruit", count="give the count", compilation="to compile"
        ).get(condition, "to reach all")
    )
    if condition == "missing" or text.endswith("to compile"):
        return dict(text=text, status="clarify evidence or goal")
    if phrase not in ("Remove redundant", "Prune unnecessary") or noun not in (
        "roads",
        "branches",
        "dependencies",
    ):
        raise ValueError("wording")
    arcs = []
    for a, b in DIAMOND + (((3, 0),) if cycle else ()):
        c = 1 if condition == "capacity" and (a, b) == (1, 3) else 2
        if condition == "reversal" and (a, b) == (1, 3):
            a, b = b, a
        u, v = (f[b], f[a]) if reverse else (f[a], f[b])
        arcs.append((u, v, c))
    amount, unit = (2000, "mg") if converted else (2, "g")
    limit = Fraction(amount, {"mg": 1000, "g": 1}[unit])
    assert limit == 2
    t = Scene(f[0], (0,) * 4, tuple(arcs), bool(reverse), int(limit))
    locks = {(f[2], f[3])} if condition == "protected" else set()
    targets = {f[3]} if text.endswith("to the fruit") else set(f[1:])
    plans = solve(t.edges(t.limit), t.root, targets, locks)
    assert plans and plans == oracle(t, targets, locks)
    fits, _, cut = mapping(SOURCE, t, "spread")
    assert not cut
    proposals = []
    for fit in fits:
        assert validate(acquire(SOURCE, "spread"), t, "spread", fit)
        m = dict(fit)
        proposals.append(frozenset((m[i], m[j]) for i, j in CHOICE))
    count = text.endswith("give the count")
    compatible = not locks and len(targets) == 3 and not count
    transfer = set(proposals) & plans if compatible else set()
    if transfer:
        assert transfer == plans
    return dict(
        text=text,
        status="count" if count else "alternatives" if len(plans) > 1 else "unique",
        retained=len(next(iter(plans))),
        plans=sorted(sorted(p) for p in plans),
        exact=text == "Remove redundant roads to reach all",
        domain=noun == "roads",
        shape=bool(fits),
        first_invalid=bool(fits) and (proposals[0] not in plans or count),
        distinct=len(set(proposals)),
        transfer=bool(transfer),
    )


def study():
    totals = Counter()
    rows = {}
    for condition in CONDITIONS:
        c = Counter()
        for args in product(
            ("Remove redundant", "Prune unnecessary"),
            ("roads", "branches", "dependencies"),
            *[range(2)] * 4,
        ):
            r = case(*args, condition)
            c[r["status"]] += 1
            for k in ("exact", "domain", "shape", "first_invalid", "transfer"):
                c[k] += int(r.get(k, False))
            c["multiple_projections"] += r.get("distinct", 0) > 1
        rows[condition] = c
        totals.update(c)
    return dict(totals=totals, conditions=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
