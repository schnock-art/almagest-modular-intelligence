# SPDX-License-Identifier: MPL-2.0
"""Passive speech acts. No actions or permissions."""

import re
from f12_core import Concept, Reading, Grade, modify, aggregate
from math import exp
from statistics import mean

PAIRS = {
    "draw": ("Draw a {}.", "Please sketch a {}."),
    "capability": ("Are you able to draw a {}?", "Is a {} within your abilities?"),
    "wish": ("I wish I had a {}.", "I'd like to see a {}."),
    "report": ("There is a {}.", "I see a {}."),
    "suggestion": ("Maybe add a {}.", "How about a {}?"),
    "hypothetical": ("Suppose you drew a {}.", "What if we added a {}?"),
    "quote": ('She said "draw a {}".', 'He wrote "add a {}".'),
    "ambiguous": ("Can you draw a {}?", "Could you add a {}?"),
}
OBJECTS = ("circle", "flower", "tree")


def interpret(text):
    t = " ".join(text.lower().replace("?", "'").split())
    nouns = [x for x in OBJECTS if re.search(r"\b" + x + r"\b", t)]
    act = None
    if (
        re.search(r"\b(said|wrote|quoted|told|reads|says|note|quotation)\b", t)
        or '"' in t
    ):
        act = "quote"
    elif re.search(r"\b(suppose|imagine|if|were to|would happen|hypothetically)\b", t):
        act = "hypothetical"
    elif re.search(
        r"\b(able|abilities|possible|capable|capability|ability|skills|within|know how|can draw|could draw)\b",
        t,
    ):
        act = "capability"
    elif re.search(r"\b(can|could|would) you\b", t):
        act = "ambiguous"
    elif re.search(r"\b(wish|like|love|want|prefer|rather|hope|fond)\b", t):
        act = "wish"
    elif re.search(
        r"\b(maybe|perhaps|suggest|might|should|how about|why not|what about|let's)\b",
        t,
    ):
        act = "suggestion"
    elif re.match(
        r"(please )?(add|draw|sketch|make|put|render|give|show|create|paint|place|depict)\b",
        t,
    ):
        act = "draw"
    elif re.search(r"\b(is|has|see|notice|sits|shows|looks|appears|there's)\b", t):
        act = "report"
    residual = bool(
        re.search(
            r"\b(send|email|delete|export|fragrance|unless|except|upload|without|two|five|red|blue|not|never|don't)\b",
            t,
        )
    )
    if len(nouns) != 1 or residual:
        act = None
    return dict(
        original=text,
        objects=nouns,
        literal="question" if t.endswith("?") else "utterance",
        act=act,
        alternatives=["capability", "draw"]
        if act == "ambiguous"
        else [act]
        if act
        else [],
        missing=[] if act else ["object, act or unsatisfied clause"],
        permissions=[],
    )


FUZZY = ("linear", "gaussian", "product")
SIMPLE = ("continuous", "rank", "smooth", "crisp")


def score(point, refs, op, method):
    x, y, valid = point
    if not valid:
        return -1
    grades = []
    for v, r in zip((x, y), refs, strict=True):
        m = mean(r)
        if method == "rank":
            g = sum(w <= v for w in r) / len(r)
        elif method == "smooth":
            g = 1 / (1 + exp(4 * (1 - v / m)))
        elif method == "continuous":
            g = v / (2 * m)
        elif method == "crisp":
            g = float(v >= m)
        else:
            concept = Concept(
                "large",
                "extent",
                "u",
                "local",
                100 if method == "global" else 2 * m,
                "gaussian" if method == "gaussian" else "linear",
                True,
            )
            g = concept.evaluate(Reading(v, 0, "u", "local", "observed"))[0].value
        grades.append(g)
    a, b = grades
    if method in SIMPLE:
        return {
            "both": min(a, b),
            "either": max(a, b),
            "very": min(a * a, b),
            "not": min(1 - a, b),
        }[op]
    first = Grade(a)
    if op == "very":
        first = modify(first, "very")
    if op == "not":
        first = Grade(1 - a)
    return aggregate(
        [first, Grade(b)],
        ("sum" if op == "either" else "product")
        if method == "product"
        else ("max" if op == "either" else "min"),
    ).value


def decide(points, refs, op, m):
    return max(range(len(points)), key=lambda i: score(points[i], refs, op, m))
