# SPDX-License-Identifier: MPL-2.0
"""Operator-only procedural English, separate from interpretation."""

from itertools import product
from random import Random


def rows(panel):
    frames = {
        "dev": [
            "{x} are {r} {y}",
            "{y} is {r} {x}",
            "{y} with {x} {r} it",
            "{x} where {y} stands {r} them",
        ],
        "Smoke": [
            "{x} appear {r} {y}",
            "{y} remains {r} {x}",
            "{r} {y} stand {x}",
            "{r} {x} lies {y}",
        ],
        "protected": [
            "{x} which are located {r} {y}",
            "{y} can be found {r} {x}",
            "{r} {y} are positioned {x}",
            "{r} {x} is positioned {y}",
        ],
        "confirmation": [
            "{y}, with {x} situated {r} it",
            "{x} for which {y} is placed {r} them",
            "{y} has {x} on its {side}",
            "{x} have {y} on their {side}",
        ],
    }[panel]
    frames += {
        "dev": [
            "{x} sit {r} {y}",
            "{y} sits {r} {x}",
            "{x} lying {r} {y}",
            "{y} lying {r} {x}",
        ],
        "Smoke": [
            "{x} near here are {r} {y}",
            "{y} here is {r} {x}",
            "{x} are placed {r} {y}",
            "{y} is placed {r} {x}",
        ],
        "protected": [
            "{y} is the landmark, {x} lie {r} it",
            "{x} are those such that {y} lies {r} them",
            "{x} seen on its {side} when observing {y}",
            "{y} seen on their {side} when observing {x}",
        ],
        "confirmation": [
            "{x} are observed {r} {y}",
            "{y} is observed {r} {x}",
            "{r} {y} one finds {x}",
            "{r} {x} one finds {y}",
        ],
    }[panel]
    for f in range(4):
        for o, t, a, r in product(range(3), range(4), range(4), range(2)):
            if panel == "dev" and (o + t + a + r) % 4 == 0:
                continue
            for b in (0, 1):
                template = frames[2 * f + b]
                x = ["red", "blue", "purple", "cyan"][t] + " objects"
                y = "the " + ["green", "yellow", "brown", "gray"][a] + " object"
                side = (["left", "right"] if not b else ["right", "left"])[r]
                q = (
                    [
                        "count objects matching:",
                        "any objects matching:",
                        "no objects matching:",
                    ][o]
                    + " "
                    + template.format(x=x, y=y, r="to the " + side + " of", side=side)
                )
                yield q, (o, t, a, r, 0), b, f


def names(panel):
    rng = Random("wort/1/" + panel)
    for i in range(2 if panel == "Smoke" else 24):
        yield (
            panel[0].lower()
            + chr(97 + i)
            + "".join(rng.choices("abcdefghijklmnop", k=6)),
            rng.choice(["red", "purple", "yellow"]),
            rng.randint(4, 10),
        )
