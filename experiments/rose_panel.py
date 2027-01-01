# SPDX-License-Identifier: MPL-2.0
"""Independent surface and layout generator. Only the operator opens FINAL."""

from random import Random
import re
import l5_data as old
from rose_history import check
from l5_audit import answer

OMIT = (0, 7, 9, 14, 18, 21)
FINAL = [
    (
        "let X be counted for me",
        "is the table occupied by any X",
        "is the table free of X",
    ),
    (
        "what I need is the number of X",
        "what I need to know is whether any X exist",
        "what I need to know is whether there are no X",
    ),
    ("X — how many exactly", "X — even one", "X — none whatsoever"),
    (
        "could you tell me the size of the set of X",
        "could you tell me whether X occur",
        "could you tell me whether X are absent",
    ),
    (
        "on the D of A how many T objects lie",
        "on the D of A does any T object lie",
        "on the D of A do no T objects lie",
    ),
    (
        "how many of the objects which are T lie D of A",
        "does any object which is T lie D of A",
        "is it false that any object which is T lies D of A",
    ),
    (
        "give the cardinality of X",
        "is the cardinality of X at least one",
        "is the cardinality of X less than one",
    ),
    (
        "ignore the other colours and count X",
        "ignore the other colours and check for any X",
        "ignore the other colours and check that there are no X",
    ),
    (
        "i'm wondering how many X we've got",
        "got any X here",
        "haven't we got even one among X? answer yes for zero",
    ),
    (
        "take A as your landmark then enumerate T objects to its D",
        "take A as your landmark then check for any T object to its D",
        "take A as your landmark then confirm no T object to its D",
    ),
    (
        "among T objects how many have A on their R",
        "among T objects is there one with A on its R",
        "among T objects are there none with A on their R",
    ),
    (
        "for each X add one to zero and give the total",
        "would adding one per X yield a positive sum",
        "would adding one per X leave zero unchanged",
    ),
    (
        "tell me how many X there would be if other colours were hidden after binding",
        "would any X remain if other colours were hidden after binding",
        "would no X remain if other colours were hidden after binding",
    ),
    (
        "find X then return their number",
        "find X then say whether the search succeeded",
        "find X then say whether the search came up empty",
    ),
    (
        "how large a group do X form",
        "is the group formed by X nonempty",
        "is the group formed by X empty",
    ),
    (
        "answer with a number for X",
        "answer yes iff at least one of X exists",
        "answer yes iff not one of X exists",
    ),
]
MOCK = [
    ("mock total X", "mock any X", "mock no X"),
    ("lab count X", "lab find any X", "lab find no X"),
]
DEV = [
    ("trial how many X", "trial is there any X", "trial are there no X"),
    ("compute count of X now", "test existence of X now", "test absence of X now"),
]


def surface(frame, i):
    t = ("red", "blue")[i // 4 % 2]
    a = "the " + ("green", "yellow")[i % 2] + " object"
    side = ("left", "right")
    d = side[i // 2 % 2]
    return (
        frame[i // 8]
        .replace("X", f"{t} objects {d} of {a}")
        .replace("D", d)
        .replace("A", a)
        .replace("T", t)
        .replace("R", side[1 - i // 2 % 2])
    )


def layout(key, n):
    rng = Random(key)
    colors = ["yellow", "green"] + [rng.choice(["blue", "red"]) for _ in range(n - 2)]
    rng.shuffle(colors)
    objects = [
        dict(id=str(j), color=c, x=3 * j - 19, y=rng.randrange(1, 100000))
        for j, c in enumerate(colors)
    ]
    rng.shuffle(objects)
    return dict(schema="ami.scene.v1", frame="table", observation=key, objects=objects)


def sample(q, key, i, n, f, b):
    doc = layout(key, n)
    return dict(q=q, key=key, i=i, doc=doc, y=answer(doc["objects"], i), f=f, b=b)


def training(blocks):
    for b in range(blocks):
        for i in range(24):
            yield sample(
                old.render(i, old.TRAIN[b % 4]),
                f"learn/{b}/{i}",
                i,
                8 + b % 3,
                b % 4,
                b,
            )


def panel(kind):
    frames = {"dev": DEV, "mock": MOCK, "final": FINAL}[kind]
    for f, frame in enumerate(frames):
        for b in range(4 if kind == "final" else 1):
            for i in range(24):
                for n in (8, 16):
                    key = f"{kind}/{f}/{b}/{i}/{n}"
                    r = sample(surface(frame, i), key, i, n, f, b)
                    r["familiar"] = old.render(i, old.TRAIN[(f + b) % 4])
                    r["noise"] = corrupt(r["q"], (b + i + f) % 6)
                    yield r


def augment(q, j):
    return q.replace("objects", "objcts" if j % 2 else "objjects", 1)


def corrupt(q, j):
    # Keep operators, polarity and all role values intact.
    return [
        lambda s: s.replace(" ", "  ", 1),
        str.upper,
        lambda s: s.replace("object", "obejct", 1),
        lambda s: s.replace("object", "obzject", 1),
        lambda s: s.replace("object", "obnect", 1),
        lambda s: s.replace("object", "OBJE CT", 1).rstrip("?"),
    ][j](q)


def verify(rows):
    seen = set()
    for r in rows:
        check(r["key"] not in seen, "duplicate identity")
        seen.add(r["key"])
        doc = r["doc"]
        for obs in (doc, old.reflect(doc)):
            y = answer(obs["objects"], r["i"])
            binding, value = old.oracle(r["i"], obs)
            actual = old.ami.solve(old.GOALS[r["i"]], old.ami.evidence(obs))
            check(
                actual["answer"] == value == y and actual["bindings"] == binding,
                "binding",
            )
        check(r["y"] == answer(doc["objects"], r["i"]), "label")
        if "noise" in r:
            check(r["q"] != r["noise"], "unchanged noise")


def overlap(rows):
    def normal(q):
        return re.sub("[^a-z]", "", q.lower())

    def grams(q):
        return {q[j : j + 3] for j in range(len(q) - 2)}

    known = {
        normal(old.render(i, f))
        for f in old.TRAIN + old.DEV + old.HELD
        for i in range(24)
    }
    known.update(normal(surface(f, i)) for f in DEV + MOCK for i in range(24))
    queries = {normal(r["q"]) for r in rows}
    check(not known & queries and len(queries) == len(FINAL) * 24, "text overlap")
    ref = list(map(grams, known))
    return dict(
        unique=len(queries),
        exact=0,
        near=sum(
            any(len(a & b) >= 0.85 * len(a | b) for b in ref)
            for a in map(grams, queries)
        ),
    )
