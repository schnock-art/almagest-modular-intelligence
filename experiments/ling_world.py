# SPDX-License-Identifier: MPL-2.0
"""L4A/1 source. Wording and answers stay on separate sides of the benchmark."""

from random import Random
from fractions import Fraction

PANELS = {
    "smoke": (10, 2),
    "dev": (100, 8),
    "cal": (200, 2),
    "stable": (300, 10),
    "fresh": (1000, 96),
}
FAMILIES = "count none exact lower upper except direction time reference condition artwork unit".split()
FRAMES = "direct polite question relative repeated combination passive cleft ellipsis lexical corrupt essential wording domain".split()

# Independently specified operation signatures. A text-only escape hatch cannot earn coverage.
CATALOGUE = [
    ("scene", ()),
    ("filter_color", (0,)),
    ("count", (1,)),
    ("exist", (1,)),
    ("unique", (1,)),
    ("relate", (4,)),
    ("difference", (0, 1)),
    ("every", (0, 1)),
    ("some", (0, 1)),
    ("not", (3,)),
    ("implies", (9, 3)),
    ("equal_integer", (2, 2)),
    ("greater_than", (2, 2)),
    ("quantity", ()),
    ("convert", (13,)),
    ("before", (4, 4)),
    ("depends", (4, 4)),
    ("transform", (4,)),
    ("requires", (17, 3)),
    ("causes", (17, 3)),
    ("possible", (3,)),
    ("necessary", (3,)),
    ("prefer", (3,)),
    ("oblige", (17,)),
    ("unless", (17, 3, 17)),
    ("maximize", (2, 3)),
    ("counterfactual", (3, 3)),
    ("source", (3,)),
    ("uncertain", (3,)),
    ("report", (2,)),
    ("teach", (17,)),
    ("choose", (0, 25)),
    ("allocate", (13, 0)),
    ("draw", (2, 1)),
    ("unknown", ()),
    ("prove_causation", (19,)),
    ("temporal_duration", (15,)),
]
# Root indices whose intention is one complete question or request.
ROOTS = (
    2,
    3,
    7,
    8,
    9,
    10,
    11,
    12,
    14,
    15,
    16,
    17,
    18,
    19,
    20,
    21,
    22,
    23,
    24,
    25,
    26,
    27,
    28,
    29,
    30,
    31,
    32,
    33,
    35,
    36,
)


def scenes(seed):
    out = []
    for i in range(3):
        r = Random(f"ling-evidence/{seed}/{i}")
        out.append(
            dict(
                source=f"observation-{i}",
                anchors=[
                    dict(
                        id=k,
                        x=r.randrange(2, 8),
                        time=r.randrange(2, 8),
                        visible=(seed + i * 0) % 2 == k,
                    )
                    for k in (0, 1)
                ],
                objects=[
                    (r.choice(["red", "blue"]), r.randrange(10), r.randrange(10))
                    for _ in range(4 + seed % 9)
                ],
            )
        )
    return out


def meaning(family, n, c, subject, seed):
    rel = ("left", "right")[seed % 2]
    time = ("before", "after")[seed % 2]
    op, col, num, arg = family, c, 0, ""
    if family in ("exact", "lower", "upper", "artwork", "condition"):
        num = n
    if family == "reference":
        arg = rel + str(seed % 2)
    if family == "direction":
        arg = rel + "0"
    if family == "time":
        arg = time + "0"
    if family == "unit":
        subject, col, num, arg = "measurement", "", n, ("m:cm", "min:s")[seed % 2]
    return (op, subject, col, num, arg)


def answer(spec, s):
    op, subject, col, n, arg = spec
    if op == "unit":
        return str(Fraction(n) * (100 if arg == "m:cm" else 60))
    if op == "artwork":
        return [n, col, subject]
    rows = s["objects"]
    selected = [x for x in rows if x[0] == col]
    k = len(selected)
    if arg:
        anchor = s["anchors"][int(arg[-1])]
        if op == "time":
            return sum(
                x[2] < anchor["time"]
                if arg.startswith("before")
                else x[2] > anchor["time"]
                for x in selected
            )
        return sum(
            x[1] < anchor["x"] if arg.startswith("left") else x[1] > anchor["x"]
            for x in selected
        )
    return {
        "count": k,
        "exact": k == n,
        "lower": k >= n,
        "upper": k <= n,
        "none": not k,
        "except": len(rows) - k,
        "condition": k if len(rows) >= n else "skip",
    }[op]


def wording(spec, slot, seed):
    op, obj, c, n, arg = spec
    noun = f"{c} {obj}"
    normal = {
        "count": f"count {noun}",
        "none": f"check for no {noun}",
        "exact": f"check for exactly {n} {noun}",
        "lower": f"check for at least {n} {noun}",
        "upper": f"check for at most {n} {noun}",
        "except": f"count {obj} except {noun}",
        "direction": f"count {noun} {arg[:-1]} of marker zero",
        "reference": f"count {noun} {arg[:-1]} of it",
        "time": f"count {noun} {arg[:-1]} marker zero",
        "condition": f"count {noun} if there are at least {n} {obj}",
        "artwork": f"draw {n} {noun}",
        "unit": f"convert {n} {arg.split(':')[0]} to {arg.split(':')[-1]}",
    }[op]
    verb, rest = normal.split(" ", 1)
    alt = {"count": "tally", "check": "test", "draw": "paint", "convert": "express"}[
        verb
    ]
    if slot == "relative" and c and op != "except":
        return normal.replace(noun, f"{obj} that are {c}")
    if slot == "corrupt":
        return [
            verb + " " + verb + " " + rest,
            verb[:-1] + "x " + rest,
            normal.replace(obj, obj.rstrip("s"))
            if c
            else normal.replace(" to ", " intoo "),
        ][seed % 3]
    if slot == "passive":
        if verb == "check":
            return "The requirement " + rest + " should be checked."
        return (
            rest
            + " should be "
            + {"draw": "drawn", "convert": "converted", "count": "counted"}[verb]
            + "."
        )
    return dict(
        direct=normal,
        polite="Please " + normal + ".",
        question="Could you " + normal + "?",
        relative="Please " + normal,
        repeated=normal + ", please.",
        combination="Could you please " + alt + " " + rest + "?",
        cleft="What I need you to do is " + normal + ".",
        ellipsis=rest + " - " + verb + "?",
        lexical={
            "draw": "illustrate",
            "count": "enumerate",
            "convert": "restate",
            "check": "ascertain",
        }[verb]
        + " "
        + rest,
        essential=normal + " and certify its origin",
        wording="Would you kindly " + normal + " for me?",
        domain=normal,
    )[slot]


def cases(panel, i):
    offset, size = PANELS[panel]
    assert 0 <= i < size
    seed = offset + i
    r = Random(f"ling-slots/{seed}")
    n = r.randint(2, 6)
    c = r.choice(("red", "blue"))
    for family in FAMILIES:
        for slot in FRAMES:
            frame = slot
            if panel not in ("fresh", "stable") and slot in (
                "passive",
                "cleft",
                "ellipsis",
                "lexical",
                "wording",
                "domain",
                "combination",
            ):
                frame = "direct"
            obj = "flowers" if family == "artwork" else "objects"
            if frame == "domain":
                obj = "lamps" if family == "artwork" else "valves"
            spec = meaning(family, n, c, obj, seed)
            text = wording(spec, frame, seed)
            if frame == "domain" and family == "unit":
                text = "For the laboratory, " + text
            if panel in ("smoke", "dev", "cal") and slot == "combination":
                text = wording(spec, "combination", seed).replace(
                    "Could you please ", ""
                )
            if (
                panel in ("smoke", "dev", "cal")
                and frame == "direct"
                and slot != "direct"
                and slot != "combination"
            ):
                text = [
                    "Please ",
                    "Can you ",
                    "Kindly ",
                    "I need you to ",
                    "You should ",
                    "Now ",
                ][
                    [
                        "passive",
                        "cleft",
                        "ellipsis",
                        "lexical",
                        "wording",
                        "domain",
                    ].index(slot)
                ] + text
            yield family, slot, text, spec
