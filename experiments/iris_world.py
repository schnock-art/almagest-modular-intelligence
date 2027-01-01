# SPDX-License-Identifier: MPL-2.0
"""Typed catalogue and synthetic evidence. No learned or policy code."""

from itertools import product
from random import Random
import language as ami

VOC = [
    ["count", "exist", "none"],
    ["red", "blue", "purple", "cyan"],
    ["green", "yellow", "brown", "gray"],
    ["left", "right", "front", "behind"],
    ["objects", "cubes"],
]
DIMS = {
    24: (3, 2, 2, 2, 1),
    48: (3, 4, 2, 2, 1),
    96: (3, 4, 4, 2, 1),
    192: (3, 4, 4, 4, 1),
    384: (3, 4, 4, 4, 2),
}


def check(test, why):
    if not test:
        raise ValueError(why)


def catalog(size):
    return list(product(*(range(n) for n in DIMS[size])))


def held(g):
    return sum(g) % 4 == 0


def inverse(g):
    o, t, a, r, h = g
    return (o, t, a, r ^ 1, h)


def typed(g):
    o, t, a, r, h = [names[j] for names, j in zip(VOC, g, strict=True)]
    target = dict(color=t)
    if h == "cubes":
        target["shape"] = "cube"
    return ami.goal(o, target, r, dict(color=a))


def scene(key, n):
    rng = Random("iris/1/" + key)
    colors = VOC[2] + VOC[1] + rng.choices(VOC[1], k=n - 8)
    rng.shuffle(colors)
    xs = rng.sample(range(-10000, 10000), n)
    ys = rng.sample(range(-10000, 10000), n)
    return dict(
        schema="ami.scene.v1",
        frame="table",
        observation=key,
        objects=[
            dict(id=str(j), x=x, y=y, color=c, shape=rng.choice(["cube", "sphere"]))
            for j, (x, y, c) in enumerate(zip(xs, ys, colors))
        ],
    )


def worlds(key):
    return [scene(key + "/small", 12), scene(key + "/big", 23)]


def oracle(g, doc):
    o, t, a, r, h = g
    obs = doc["objects"]
    (ref,) = [i for i, v in enumerate(obs) if v["color"] == VOC[2][a]]
    order = sorted(range(len(obs)), key=lambda j: obs[j]["x" if r < 2 else "y"])
    cut = order.index(ref)
    side = order[:cut] if r in (0, 3) else order[cut + 1 :]
    ids = sorted(
        j
        for j in side
        if obs[j]["color"] == VOC[1][t] and (not h or obs[j]["shape"] == "cube")
    )
    return [ref, ids], str(len(ids)) if o == 0 else (
        "yes" if bool(ids) == (o == 1) else "no"
    )


def solve(g, doc):
    s = ami.evidence(doc)
    res = ami.solve(typed(g), s)
    check(res["status"] == "executed", "unresolved binding")
    return res["bindings"], res["answer"]


def verify(g, docs):
    for d in docs:
        check(solve(g, d) == oracle(g, d), "independent oracle mismatch")


def phrase(g, reverse, frame):
    o, t, a, r, h = g
    subject = VOC[1][t] + " " + VOC[4][h]
    anchor = "the " + VOC[2][a] + " object"
    rel = ["to the left of", "to the right of", "in front of", "behind"][
        r ^ int(reverse)
    ]
    if reverse:
        link = [
            f"{anchor} stands {rel} them",
            f"{anchor} lies {rel} them",
            f"{anchor} is positioned {rel} them",
            f"{anchor} is {rel} them",
        ][frame % 4]
        noun = [
            f"{subject} such that {link}",
            f"{subject} for which {link}",
            f"{subject} where {link}",
            f"{subject} satisfying this condition: {link}",
        ][frame % 4]
    else:
        noun = [
            f"{subject} standing {rel} {anchor}",
            f"{subject} which lie {rel} {anchor}",
            f"{subject} positioned {rel} {anchor}",
            f"{subject} that are {rel} {anchor}",
        ][frame % 4]
    if frame == 4:
        noun = (
            f"given {anchor}, {subject} with that landmark {rel} them"
            if reverse
            else f"given {anchor}, {subject} {rel} that landmark"
        )
    if frame == 5:
        noun = (
            f"{subject} with {anchor} {rel} them"
            if reverse
            else f"{subject} {rel} {anchor}"
        )
    prefixes = [
        ("report the count of", "test for any", "test for no"),
        ("how many qualify among", "are there any", "are there no"),
        (
            "determine the number of",
            "is there at least one among",
            "is the following collection empty:",
        ),
        ("give a tally for", "does anything qualify among", "is nothing found among"),
        ("count for this query:", "check if any qualify:", "check if none qualify:"),
        (
            "count the qualifying",
            "is there any match among",
            "are there zero matches among",
        ),
    ]
    if frame == 6:
        noun = (
            f"{subject} with {anchor} {rel} their position"
            if reverse
            else f"{subject} with their position {rel} {anchor}"
        )
        return (
            ("find the number of", "check existence of", "verify the absence of")[o]
            + " "
            + noun
        )
    if frame == 7:
        noun = f"{anchor} is {rel} them" if reverse else f"they are {rel} {anchor}"
        return (
            f"using {subject}, "
            + ("how many pass", "does any pass", "do none pass")[o]
            + f" this test: {noun}"
        )
    return prefixes[frame][o] + " " + noun


def lessons(size):
    for g in catalog(size):
        if not held(g):
            for rev, frame in product([False, True], (0, 1, 4, 5, 6, 7)):
                yield phrase(g, rev, frame), g, rev


def reversal(frame, g):
    o, t, a, r, h = g
    return frame[o].format(t=VOC[1][t], a=VOC[2][a], r=VOC[3][1 - r])


DEV = [
    (
        "how many {t} objects see the {a} object on their {r}",
        "do any {t} objects see the {a} object on their {r}",
        "do no {t} objects see the {a} object on their {r}",
    ),
    (
        "the {a} object lies on the {r} side of what number of {t} objects",
        "does the {a} object lie on the {r} side of any {t} objects",
        "does the {a} object lie on the {r} side of no {t} objects",
    ),
]


def damage(q, j, dev=False):
    token = next(w for w in VOC[1] if w in q)
    if dev:
        bad = token[0] + token
    else:
        bad = [
            token[:1] + token[2:],
            token[:1] + token[2] + token[1] + token[3:],
            token[:1] + "x" + token[1:],
        ][j % 3]
    return q.replace(token, bad, 1)


def examination(smoke):
    if smoke:
        frames = [
            (
                "lab tally {t} objects with the {a} object on their {r}",
                "lab any {t} objects with the {a} object on their {r}",
                "lab no {t} objects with the {a} object on their {r}",
            )
        ]
    else:
        from iris_blind import FRAMES

        frames = FRAMES
    result = []
    for f, frame in enumerate(frames):
        for j, g in enumerate(catalog(96)):
            q = reversal(frame, g)
            result.append(
                dict(
                    q=q,
                    damaged=damage(q, f + j),
                    g=list(g),
                    f=f,
                    key=f"perspective/{smoke}/{f}/{j}",
                    forward=phrase(g, False, 2),
                )
            )
    return result
