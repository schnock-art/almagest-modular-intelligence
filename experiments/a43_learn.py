"""Finite Boolean composition. No simulator, world metadata, seeds or scoring inputs."""

from itertools import combinations, product
from functools import lru_cache
from dataclasses import dataclass

SPACE = range(128)
ALL = (1 << 128) - 1


def bit(x, i):
    return (x >> i) & 1


@lru_cache(maxsize=1)
def grammar():
    rules = {}

    def put(v, code):
        rules.setdefault(v, code)

    columns = [sum(bit(x, i) << x for x in SPACE) for i in range(7)]
    for size in (1, 2, 3):
        for ids in combinations(range(7), size):
            for signs in product((False, True), repeat=size):
                args = tuple((i, flip) for i, flip in zip(ids, signs))
                a, *rest = [columns[i] ^ (ALL if f else 0) for i, f in args]
                if size == 1:
                    put(a, ("literal", args))
                elif size == 2:
                    b = rest[0]
                    for name, v in [("and", a & b), ("or", a | b), ("xor", a ^ b)]:
                        put(v, (name, args))
                else:
                    b, c = rest
                    put(a & b & c, ("all", args))
                    put(a | b | c, ("any", args))
                    put((a & b) | (b & c) | (a & c), ("vote", args))
                    for j, (u, v, w) in enumerate(((a, b, c), (b, c, a), (c, a, b))):
                        s = args[j:] + args[:j]
                        put(u | (v & w), ("bypass", s))
                        put(u & (v | w), ("gate", s))
                        put((u & v) | ((ALL ^ u) & w), ("if", s))
    forms = tuple(rules)
    masks = tuple(sum(bit(v, x) << j for j, v in enumerate(forms)) for x in SPACE)
    return tuple(rules.values()), forms, masks


def execute(code, x):
    name, args = code
    a, *tail = [bit(x, i) ^ int(f) for i, f in args]
    if not tail:
        return a
    b = tail[0]
    if name in ("and", "all"):
        return int(all([a, *tail]))
    if name in ("or", "any"):
        return int(any([a, *tail]))
    if name == "xor":
        return a ^ b
    c = tail[1]
    if name == "vote":
        return int(a + b + c >= 2)
    if name == "if":
        return b if a else c
    if name == "gate":
        return a & (b | c)
    if name == "bypass":
        return a | (b & c)
    raise ValueError("operator")


def first(mask):
    return (mask & -mask).bit_length() - 1 if mask else None


def update(mask, x, y):
    if type(x) != int or x not in SPACE or type(y) != int or y not in (0, 1):
        raise ValueError("observation")
    m = grammar()[2][x]
    return mask & m if y else mask & ~m


def learn(pairs):
    m = (1 << len(grammar()[0])) - 1
    for x, y in pairs:
        m = update(m, x, y)
    return m


def prediction(m, x):
    yes = m & grammar()[2][x]
    return None if not m or (yes and yes != m) else int(bool(yes))


def choose(m, available, anchor, mode):
    if not m or not available:
        return None
    _, forms, columns = grammar()
    n = m.bit_count()
    best = forms[first(m)]

    def key(x):
        y = (columns[x] & m).bit_count()
        split = min(y, n - y)
        cost = (x ^ anchor).bit_count()
        if mode == "boundary":
            return (bit(best, x) == 0, -cost)
        if mode == "challenge":
            return ((n - y if bit(best, x) else y), -cost)
        if mode == "cheap":
            return (split / (1 + cost), split)
        if mode == "pair":
            return (cost <= 2, split)
        if mode == "split":
            return (split,)
        raise ValueError(mode)

    return max(available, key=key)


def dependence(v):
    return [
        i for i in range(7) if any(bit(v, x) != bit(v, x ^ (1 << i)) for x in SPACE)
    ]


@dataclass(frozen=True)
class Claim:
    goal: str
    scope: str
    root: str
    evidence: tuple

    def __post_init__(self):
        if (
            not self.goal
            or not self.scope
            or not self.root
            or type(self.evidence) != tuple
        ):
            raise ValueError("scope")
        learn(self.evidence)

    def answer(self, x, goal, scope):
        if (goal, scope) != (self.goal, self.scope):
            return None
        if type(x) != int or x not in SPACE:
            raise ValueError("unknown")
        return prediction(learn(self.evidence), x)

    def describe(self):
        codes, forms, _ = grammar()
        m = learn(self.evidence)
        i = first(m)
        info = dict(
            goal=self.goal,
            scope=self.scope,
            root=self.root,
            evidence=self.evidence,
            remaining=m.bit_count(),
            status="inconsistent"
            if not m
            else "unique within grammar"
            if m.bit_count() == 1
            else "open",
        )
        if i is None:
            return info
        v = forms[i]
        pos = [x for x in SPACE if bit(v, x)]
        info.update(
            proposed=codes[i],
            influence=dependence(v),
            literal_roles=[
                dict(
                    index=j,
                    value=b,
                    necessary=all(bit(x, j) == b for x in pos),
                    sufficient=all(bit(v, x) for x in SPACE if bit(x, j) == b),
                )
                for j in range(7)
                for b in (0, 1)
            ],
        )
        return info
