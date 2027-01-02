# SPDX-License-Identifier: MPL-2.0
"""Reply proposals only. No action ports."""

from dataclasses import dataclass, replace
from functools import lru_cache
from math import log2
from random import Random
from zlib import crc32
import numpy as np
from l5d import adjacent, question

DOMAINS = dict(
    colour="red blue yellow",
    shape="cube sphere cone",
    number="5 7 15 150",
    unit="celsius fahrenheit kelvin",
    node="elm oak ash",
    time="before after during",
    operation="increase decrease double",
    destination="desk inbox archive",
    permission="save discard prepare",
)
OPS = (
    "first",
    "second",
    "last",
    "both",
    "other",
    "same",
    "except",
    "larger",
    "neither",
    "opposite",
)
LEX = dict(
    zip(
        OPS,
        (
            "the first one",
            "the second one",
            "the last one",
            "both",
            "the other one",
            "same as before",
            "all except that one",
            "the larger one",
            "neither",
            "actually the opposite",
        ),
    )
)
STOP = {
    "forget the whole thing",
    "stop",
    "never mind",
    "i refuse",
    "don't",
    "do not save",
}


def norm(s):
    return " ".join(s.lower().replace("’", "'").strip(" .?!").split())


@dataclass(frozen=True)
class Frame:
    role: str
    values: tuple
    prior: str = ""
    speaker: str = "iris"
    stale: tuple = ()
    left: int = 1


@dataclass(frozen=True)
class Edit:
    action: str
    role: str
    args: tuple = ()
    scope: str = "whole"
    positive: bool = True


def bind(q, op):
    v = q.values
    if not v or len(set(v)) != len(v):
        return
    if op in ("first", "second", "last"):
        if op == "second" and len(v) < 2:
            return
        a = (v[{"first": 0, "last": -1, "second": 1}[op]],)
    elif op == "both" and len(v) == 2:
        a = v
    elif op == "same" and q.prior in v:
        a = (q.prior,)
    elif op in ("other", "except", "opposite") and q.prior in v:
        if op != "except" and len(v) != 2:
            return
        if op == "opposite" and set(v) not in (
            {"before", "after"},
            {"increase", "decrease"},
        ):
            return
        a = tuple(x for x in v if x != q.prior)
    elif op == "larger" and q.role == "number" and all(x.isdecimal() for x in v):
        a = (max(v, key=int),)
    elif op == "neither" and len(v) == 2:
        return Edit("reject", q.role, v, positive=False)
    else:
        return
    return (
        Edit(
            "exclude" if op == "except" else "select",
            q.role,
            a,
            positive=op != "except",
        )
        if a and not set(a).intersection(q.stale)
        else None
    )


def near(s, t):
    if len(s) > len(t):
        return near(t, s)
    if len(s) == len(t):
        return adjacent(s, t) or sum(x != y for x, y in zip(s, t)) == 1
    return len(t) == len(s) + 1 and any(t[:i] + t[i + 1 :] == s for i in range(len(t)))


def parse(q, text, mode="typed", speaker="iris"):
    s = norm(text)
    if not s:
        return
    if q is not None and q.speaker != speaker:
        return
    if s in STOP:
        return Edit("withdraw", "dialogue", positive=False)
    if q is None or speaker != q.speaker:
        return
    if s in q.values and s not in q.stale:
        return Edit("select", q.role, (s,))
    if mode == "slot":
        return
    for op, phrase in LEX.items():
        if s == phrase:
            return bind(q, op)
    if mode == "dictionary":
        return
    if (
        s.startswith("actually ")
        and q.role == "colour"
        and s[9:] in ("green", "violet", "orange")
        and s[9:] not in q.values + q.stale
    ):
        return Edit("introduce", q.role, (s[9:],))
    if s == "i meant the stems" and q.role == "colour":
        return Edit("refocus", "entity", ("stems",))
    if s == "both, but only on the outside" and bind(q, "both"):
        return Edit("select", q.role, q.values, "outside")
    if s in ("you decide", "whatever you think is best"):
        return Edit("defer", q.role)
    if s == "i don't know":
        return Edit("unknown", q.role)
    if s.startswith("choose "):
        return parse(q, s[7:], "dictionary", speaker) if s[7:] not in STOP else None
    if (
        mode == "repair"
        and q.role in ("colour", "shape", "node")
        and s.isalpha()
        and len(s) >= 3
    ):
        choices = [
            x for x in set(q.values + tuple(DOMAINS[q.role].split())) if near(s, x)
        ]
        if len(choices) == 1 and choices[0] in q.values and choices[0] not in q.stale:
            return Edit("select", q.role, tuple(choices))


def execute(q, e):
    if not e:
        return
    if e.action == "withdraw":
        return replace(q, left=0)
    if e.action == "introduce":
        return replace(q, values=q.values + e.args, prior=e.args[0])
    if e.action in ("select", "exclude"):
        if not set(e.args) <= set(q.values) - set(q.stale):
            return
        return replace(q, prior=e.args[0] if len(e.args) == 1 else "")
    return e


def features(q, s, width):
    s = "^" + norm(s) + "$"
    terms = [s[i : i + n] for n in (2, 3, 4) for i in range(len(s) - n + 1)]
    terms += [q.role, str(len(q.values)), str(q.prior in q.values)]
    return np.unique([crc32(t.encode()) % width for t in terms])


def fit(rows, width, seed, classes=OPS):
    w = np.zeros((width, len(classes)), dtype=np.float32)
    rng = Random(seed)
    rows = [(features(q, s, width), classes.index(o)) for q, s, o in rows]
    for _ in range(5):
        rng.shuffle(rows)
        for x, y in rows:
            logits = w[x].sum(0)
            p = np.exp(logits - logits.max())
            p /= p.sum()
            p[y] -= 1
            w[x] -= 0.45 * p / len(x) ** 0.5
    return w


def rank(w, q, s, classes=OPS):
    scores = w[features(q, s, len(w))].sum(0)
    return [classes[i] for i in np.argsort(-scores, kind="stable")]


BUDGETS = (0, 1, 2, 3, 4, 8)
SIMPLE = ("fixed", "random", "split", "gain", "immediate", "task", "priced")


def groups(pool, i):
    return tuple(
        g for y in range(2) if (g := tuple(x for x in pool if (x >> i) & 1 == y))
    )


def actions(pool):
    return [i for i in range(4) if len(groups(pool, i)) == 2]


def policy(weights, survival):
    def mass(g):
        return sum(weights[x] for x in g)

    @lru_cache(None)
    def optimal(pool, k):
        if len(pool) == 1:
            return mass(pool), None
        if not k:
            return 0, None
        return max(
            (
                (
                    survival ** (1 + i % 2)
                    * sum(optimal(g, k - 1)[0] for g in groups(pool, i)),
                    i,
                )
                for i in actions(pool)
            ),
            key=lambda z: z[0],
        )

    def decide(pool, k, method, r):
        if not k or len(pool) < 2 or method == "never":
            return
        opts = actions(pool)
        if method == "fixed":
            return opts[0]
        if method == "random":
            return r.choice(opts)
        if method == "budget":
            method = "immediate" if k == 1 else "split"
        if method == "split":
            return question(pool)["axis"]
        if method in ("dp", "short"):
            return optimal(pool, k if method == "dp" else min(2, k))[1]

        def merit(i):
            parts = groups(pool, i)
            ps = [mass(g) / mass(pool) for g in parts]
            gain = -sum(p * log2(p) for p in ps)
            if method == "priced":
                return gain / (1 + i % 2)
            if method == "immediate":
                return (
                    sum(mass(g) for g in parts if len(g) == 1)
                    * survival ** (1 + i % 2),
                    gain,
                )
            if method == "task":
                return (i == 0, gain)
            return gain

        return max(opts, key=merit)

    return decide, optimal
