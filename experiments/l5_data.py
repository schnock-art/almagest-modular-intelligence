# SPDX-License-Identifier: MPL-2.0
"""L5A/1. No private library or examiner inputs."""

from itertools import product
from random import Random
import re
import language as ami

SLOTS = list(
    product(
        ("count", "exist", "none"),
        ("red", "blue"),
        ("left", "right"),
        ("green", "yellow"),
    )
)
GOALS = [ami.goal(o, dict(color=t), r, dict(color=a)) for o, t, r, a in SLOTS]
ANS = ["yes", "no"] + list(map(str, range(22)))
TRAIN = [
    ("count X", "are there any X", "are there no X"),
    ("how many X are there", "do you see any X", "is it true there are no X"),
    ("X should be counted", "do any X exist", "confirm no X exist"),
    ("give the count of X", "any X present", "zero X present?"),
]
DEV = [
    ("please count X", "please check for any X", "please check for no X"),
    ("number of X please", "are any X visible", "are no X visible"),
]
HELD = [
    (
        "it is X that you should count",
        "it is X whose existence is queried",
        "it is X whose absence is queried",
    ),
    ("X in total?", "X at all?", "X entirely absent?"),
    (
        "report how many X you find",
        "report whether you find any X",
        "report whether you find no X",
    ),
    (
        "the count of X is sought",
        "the presence of X is to be tested",
        "the absence of X is to be tested",
    ),
    (
        "for X give the number",
        "for X is there at least one",
        "for X is there not even one",
    ),
    ("tally X", "spot any X?", "not a single one among X?"),
    (
        "what would you get by counting X",
        "would a search for X succeed",
        "would a search for X fail",
    ),
    (
        "if you consider X how many are present",
        "if you consider X are some present",
        "if you consider X are none present",
    ),
]
GUARDS = [
    " except the smallest",
    " and predict tomorrow",
    " cancel this",
    " withdraw this",
]


def require(test, reason):
    if not test:
        raise ValueError(reason)


def render(i, frame):
    op, t, r, a = SLOTS[i]
    return frame[["count", "exist", "none"].index(op)].replace(
        "X", f"{t} objects {r} of the {a} object"
    )


def scene(key, n):
    rng = Random(key)
    colors = ["green", "yellow"] + [rng.choice(["red", "blue"]) for _ in range(n - 2)]
    xs = rng.sample(range(-9999, 10000), n)
    objs = [
        dict(id=str(j), color=c, x=x, y=0) for j, (x, c) in enumerate(zip(xs, colors))
    ]
    rng.shuffle(objs)
    return dict(schema="ami.scene.v1", frame="table", observation=key, objects=objs)


def reflect(doc):
    return dict(
        doc,
        observation=doc["observation"] + "R",
        objects=[dict(o, x=-o["x"]) for o in doc["objects"]],
    )


def oracle(i, d):
    op, t, r, a = SLOTS[i]
    obs = d["objects"]
    (ref,) = [j for j, v in enumerate(obs) if v["color"] == a]
    x = obs[ref]["x"]
    ids = [
        j
        for j, v in enumerate(obs)
        if v["color"] == t and (v["x"] < x if r == "left" else v["x"] > x)
    ]
    return [ref, ids], str(len(ids)) if op == "count" else (
        "yes" if bool(ids) == (op == "exist") else "no"
    )


def rows(split, blocks):
    frames = {"train": TRAIN, "dev": DEV, "fresh": TRAIN, "mock": DEV, "held": HELD}[
        split
    ]
    for b in range(blocks):
        for j in range(24):
            i = j if b % 2 == 0 else 23 - j
            f = b % len(frames)
            key = f"l5/1/{split}/{b}/{i}"
            d = scene(key, 8 + b % 3 if split != "held" else 12 + b % 3)
            yield dict(
                key=key, i=i, f=f, q=render(i, frames[f]), doc=d, y=oracle(i, d)[1]
            )


def verify(records):
    seen = set()
    for row in records:
        i = row["i"]
        for d in [row["doc"], reflect(row["doc"])]:
            sig = tuple(sorted((v["color"], v["x"]) for v in d["objects"]))
            require(sig not in seen, "scene overlap")
            seen.add(sig)
            binding, y = oracle(i, d)
            result = ami.solve(GOALS[i], ami.evidence(d))
            require(
                result["bindings"] == binding and result["answer"] == y,
                "oracle mismatch",
            )
            if d is row["doc"]:
                require(y == row["y"], "label drift")


def typo(q):
    m = re.search("red|blue", q)
    k = m.start()
    return q[:k] + q[k + 1] + q[k] + q[k + 2 :]


def baseline(q, bridge):
    if bridge:
        q = re.sub("^(.+) should be counted$", r"count \1", q)
    try:
        return GOALS.index(ami.parse(q))
    except ValueError:
        return None


def execute(i, d, q):
    if i is None or any(
        x in q.lower() for x in ["except", "predict", "cancel", "withdraw"]
    ):
        return None
    try:
        return ami.solve(GOALS[i], ami.evidence(d))["answer"]
    except ValueError:
        return None
