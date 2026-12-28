"""A4.2 correspondence. No generation roles, family names, or labels in this module."""

from dataclasses import dataclass
from collections import Counter
from functools import lru_cache
import math
from a12 import program, exchange


@dataclass(frozen=True)
class Scene:
    root: int
    values: tuple
    arcs: tuple
    reverse: bool = False
    limit: int = 1

    def __post_init__(self):
        n = len(self.values)
        if not (
            1 <= n <= 9
            and 0 <= self.root < n
            and self.limit in (1, 2, 3)
            and type(self.reverse) is bool
            and all(type(x) is int and 0 <= x <= 9 for x in self.values)
        ):
            raise ValueError("invalid carrier")
        if (
            len(self.arcs) > 64
            or len({(a, b) for a, b, _ in self.arcs}) != len(self.arcs)
            or not all(
                0 <= a < n and 0 <= b < n and a != b and c in (1, 2, 3)
                for a, b, c in self.arcs
            )
        ):
            raise ValueError("invalid edges")

    def edges(self, limit=1):
        return frozenset(
            (b, a) if self.reverse else (a, b) for a, b, c in self.arcs if c >= limit
        )


@dataclass(frozen=True)
class Skill:
    scene: Scene
    goal: str
    code: tuple

    def __post_init__(self):
        if self.goal not in ("near", "spread") or self.code != recipe(self.goal):
            raise ValueError("unsupported recipe revision")


def recipe(goal):
    if goal == "near":
        return ("image", "cardinality")
    if goal == "spread":
        return ("closure", "image", "cardinality")
    raise ValueError("unknown goal")


def acquire(s, goal):
    return Skill(s, goal, recipe(goal))


def view(s, goal):
    edges = s.edges(s.limit if goal == "spread" else 1)
    if goal == "near":
        edges = frozenset((a, b) for a, b in edges if a == s.root)
    nodes = {s.root}
    if goal == "whole":
        nodes.update(range(len(s.values)))
    else:
        # Weak component is conservative. Keep incoming dependencies too.
        while True:
            larger = nodes | {v for e in edges if nodes.intersection(e) for v in e}
            if nodes == larger:
                break
            nodes = larger
    return frozenset(nodes), frozenset((a, b) for a, b in edges if a in nodes)


def profile(v):
    nodes, e = v
    left = Counter(i for i, j in e)
    right = Counter(j for i, j in e)
    return {i: (left[i], right[i]) for i in nodes}


def mapping(s, t, goal, budget=4096):
    sn, se = view(s, goal)
    tn, te = view(t, goal)
    x = profile((sn, se))
    y = profile((tn, te))
    if len(sn) != len(tn) or Counter(x.values()) != Counter(y.values()):
        return [], 0, False
    choices = {
        i: sorted(j for j in tn if x[i] == y[j] and (i == s.root) == (j == t.root))
        for i in sn
    }
    order = sorted(sn, key=lambda i: (len(choices[i]), i))
    out = []
    work = 0
    pairs = {}

    def visit():
        nonlocal work
        if len(pairs) == len(order):
            out.append(tuple(sorted(pairs.items())))
            return True
        i = order[len(pairs)]
        for j in choices[i]:
            if j in pairs.values():
                continue
            if work >= budget:
                return False
            work += 1
            if any(
                (((i, a) in se) != ((j, b) in te)) or (((a, i) in se) != ((b, j) in te))
                for a, b in pairs.items()
            ):
                continue
            pairs[i] = j
            if not visit():
                return False
            del pairs[i]
        return True

    complete = visit()
    return out, work, not complete


def compatible(skill, t, goal):
    return skill.goal == goal and (goal == "near" or skill.scene.limit == t.limit)


def validate(skill, t, goal, pairs):
    if not compatible(skill, t, goal):
        return False
    s = skill.scene
    sn, se = view(s, goal)
    tn, te = view(t, goal)
    f = dict(pairs)
    return (
        len(f) == len(pairs) == len(tn)
        and set(f) == sn
        and set(f.values()) == tn
        and f[s.root] == t.root
        and {(f[i], f[j]) for i, j in se} == te
    )


def bind(code, t, root, limit):
    # Rebind the endpoint convention and values. No source answer survives.
    inputs = [
        dict(relation=[1, 1, sorted((a, b) for a, b, c in t.arcs if c >= limit)]),
        dict(set=[1, 1 << root]),
    ]
    steps = []
    edge = 0
    if t.reverse:
        steps.append(("inverse_relation", 0))
        edge = 2
    for op in code:
        steps.append((op, 1, edge) if op == "image" else (op, edge))
        edge = 1 + len(steps)
    return program(inputs, *steps)


def transfer(skill, t, goal, pairs):
    if not validate(skill, t, goal, pairs):
        raise ValueError("invalid transfer")
    return bind(
        skill.code,
        t,
        dict(pairs)[skill.scene.root],
        skill.scene.limit if goal == "spread" else 1,
    )


def execute(w, p):
    result = exchange(w, p)
    if "Err" in result:
        raise ValueError(result["Err"])
    return result["Ok"][-1]["count"]


def shape(s):
    e = s.edges()
    left = {i for i, j in e}
    return len(s.values), len(e), sum(j in left for i, j in e)


def features(s, t, g):
    a, b = view(s, g), view(t, g)
    x, y = profile(a), profile(b)
    common = sum((Counter(x.values()) & Counter(y.values())).values())
    return (
        common / max(len(x), len(y)),
        (1 + min(len(a[1]), len(b[1]))) / (1 + max(len(a[1]), len(b[1]))),
        1 - abs(s.values[s.root] - t.values[t.root]) / 10,
    )


def grade(v, op):
    if op == "minimum":
        return min(v)
    if op == "product":
        return math.prod(v)
    if op == "weighted":
        return 0.6 * v[0] + 0.3 * v[1] + 0.1 * v[2]
    return sum(v) / len(v)


def retrieve(bank, t, g):
    # The score arms only order sources. They never issue a certificate.
    first = {}
    costs = Counter()
    records = []
    for i, k in enumerate(bank):
        s = k.scene
        same = k.goal == g
        applicable = compatible(k, t, g)
        whole, work, cut = mapping(s, t, "whole")
        costs["whole"] += work
        costs["cuts"] += int(cut)
        for name, ok in (
            ("random", True),
            ("identity", s == t and same),
            ("typed", same),
            ("shape", shape(s) == shape(t)),
            ("exact", bool(whole) and not cut),
        ):
            if ok:
                first.setdefault(name, i)
        costs["typed"] += same
        record = dict(features=features(s, t, g), whole=len(whole), matches=0)
        if applicable:
            u, v = view(s, g), view(t, g)
            if len(u[0]) == len(v[0]) and Counter(profile(u).values()) == Counter(
                profile(v).values()
            ):
                costs["filtered"] += 1
                maps, work, cut = mapping(s, t, g)
                costs["goal"] += work
                costs["cuts"] += int(cut)
                if not cut and maps and validate(k, t, g, maps[0]):
                    first.setdefault("goal", i)
                    record.update(matches=len(maps), witness=maps[0])
        records.append(record)
    for op in ("minimum", "product", "weighted", "mean", "attribute"):
        first[op] = max(
            range(len(bank)),
            key=lambda i: (
                records[i]["features"][-1]
                if op == "attribute"
                else grade(records[i]["features"], op)
            ),
        )
    return first, records, dict(costs)


@lru_cache(maxsize=32)
def cached(skill, target, goal):
    matches, _, cut = mapping(skill.scene, target, goal)
    if cut:
        raise ValueError("exhausted")
    if not matches:
        raise ValueError("absent")
    return matches[0]


def investigate(worlds, goal):
    # A single missing edge, two independently supplied possible worlds.
    if len(worlds) != 2:
        raise ValueError("binary observation required")
    answers = []
    for t in worlds:
        e = t.edges(t.limit if goal == "spread" else 1)
        known = {j for i, j in e if i == t.root}
        if goal == "spread":
            while True:
                more = known | {j for i, j in e if i in known}
                if known == more:
                    break
                known = more
        answers.append(len(known))
    return answers[0] if answers[0] == answers[1] else None
