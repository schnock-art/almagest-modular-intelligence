# SPDX-License-Identifier: MPL-2.0
"""Experimental worlds, private labels and scripts. Never imported by selectors."""

from random import Random
from itertools import product

FAMILIES = "lexical referent attachment quantifier negation collective time units frame class priority conflict history output".split()
PROMPTS = (
    "Is the bank close?",
    "Which flower did you mean?",
    "Draw five flowers near a tree with red petals.",
    "Is there a tree near each flower?",
    "Are they not all red?",
    "Move them together.",
    "Use the last reading.",
    "Is it over five?",
    "Pick the left one.",
    "Choose a large flower.",
    "Prefer warmth or balance?",
    "Keep the earlier colour.",
    "Use the same garden.",
    "Show the result.",
)
KINDS = (
    "balanced shared history constraint missing blind impossible unavailable".split()
)
CHANNELS = "incomplete ambiguous contradictory incorrect decline unknown indirect correction revision".split()


def graded(seed):
    r = Random(f"grade/{seed}")
    for i in range(32):
        refs = []
        for _ in range(2):
            scale = r.choice([7, 18, 260, 950] if seed >= 640000 else [35, 50, 75])
            refs.append(sorted(r.sample(range(scale, scale * 10), 31)))
        pts = [
            (r.choice(refs[0]), r.choice(refs[1]), r.random() > 0.15) for _ in range(3)
        ]
        pts[0] = (*pts[0][:2], True)
        op = ("both", "either", "very", "not")[i % 4]

        def utility(p):
            if not p[2]:
                return -1
            a, b = (rr.index(x) + 1 for rr, x in zip(refs, p))
            return (
                min(a, b) * 31,
                max(a, b) * 31,
                min(a * a, b * 31),
                min(31 - a, b) * 31,
            )[i % 4]

        best = max(map(utility, pts))
        yield pts, refs, op, [j for j, p in enumerate(pts) if utility(p) == best]


def world(seed, f, k):
    r = Random(f"scene/{seed}/{f}/{k}")
    order = r.sample(range(8), 8)
    actual = order.index((seed + f) % 8)
    goal = [x % 2 for x in order]
    evidence = []
    if k == "shared":
        goal = [f % 2] * 8
    if k == "history":
        evidence = [[actual]]
    if k == "constraint":
        evidence = [[i for i, x in enumerate(order) if x % 2 == order[actual] % 2]]
    if k == "impossible":
        evidence = [[]]
    if k in ("missing", "blind"):
        goal = [0] * 8
    qs = []

    def add(name, fn, cost, rel=1, private=False, direct=False):
        qs.append(
            dict(
                name=name,
                values=[fn(x) for x in order],
                cost=cost,
                reliability=rel,
                private=private,
                direct=direct,
            )
        )

    add("which pair", lambda x: x // 2, 2)
    add("which half", lambda x: x // 4, 1)
    add("private identity", lambda x: x, 9, private=True)
    if k != "unavailable":
        add(
            "which outcome",
            lambda x: x % 2 if f % 3 else int(x < 3),
            2,
            0.8,
            direct=True,
        )
        add("compare previews", lambda x: (x % 2) + 2 * (x // 4), 3, 0.95)
        add("which group", lambda x: x % 3, 1, 0.9)
    if seed >= 640000:
        r.shuffle(qs)
    w = dict(
        text=PROMPTS[f],
        goal=goal,
        evidence=evidence,
        complete=k != "missing",
        questions=qs,
        historical=r.sample(range(8), 8),
        linguistic=r.sample(range(8), 8),
    )
    truth = (
        None if k == "impossible" else 1 if k in ("missing", "blind") else goal[actual]
    )
    return w, actual, truth


def episode(w, a, truth, plan, channel="answer"):
    from lc_questions import revise

    ids, y, name = plan
    cost = 0
    if name:
        q = next(x for x in w["questions"] if x["name"] == name)
        cost = q["cost"]
        if channel == "revision":
            a = next(i for i in ids if w["goal"][i] != truth)
            truth = w["goal"][a]
        v = q["values"][a]
        if channel == "incorrect":
            v = next(t for t in q["values"] if t != v)
            channel = "answer"
        ids, y = revise(
            w,
            ids,
            name,
            (
                channel,
                v
                if channel in ("answer", "indirect", "revision", "correction")
                else None,
            ),
        )
    return [
        int(y is not None and y == truth),
        int(y is not None),
        int(bool(name)),
        cost,
        len(ids),
    ]


def cases(seed):
    for f, k in product(range(14), KINDS):
        yield f, k, world(seed, f, k)
