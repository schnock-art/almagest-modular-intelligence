# SPDX-License-Identifier: MPL-2.0
"""Illustrative adapters outside all registered language panels."""

import re
from ling_graph import build
from ling_bind import guarded


def scene():
    return dict(
        source="illustration-1",
        complete=True,
        kinds=["flowers"] * 5,
        objects=[
            (c, x, x)
            for c, x in zip(["red", "blue", "red", "red", "blue"], [1, 3, 5, 7, 9])
        ],
        anchors=[
            dict(id=0, x=4, time=4, visible=False),
            dict(id=1, x=8, time=8, visible=True),
        ],
    )


def scope():
    text = "Draw five flowers unless doing so would cause them to overlap, in which case draw as many as possible while preserving symmetry."
    # Hand-bound graph for the semantic infrastructure control.
    g = build(
        [
            ("scene", [], ["flowers"]),
            ("literal", [], [5]),
            ("draw", [1, 0], []),
            ("overlap", [2], []),
            ("symmetric", [2], []),
            ("maximize", [1, 4], ["feasible count up to requested"]),
            ("optimize", [2, 5], []),
            ("unless", [2, 3, 6], []),
            ("constrain", [7, 4], ["all outcomes"]),
        ]
    )
    results = []
    for width in (136, 92, 18):
        feasible = []
        for count in range(1, 6):
            xs = [width / 2 + 24 * (i - (count - 1) / 2) for i in range(count)]
            if all(11 <= x <= width - 11 for x in xs):
                feasible.append(xs)
        chosen = max(feasible, key=len, default=[])
        capacity = min(5, (width + 2) // 24)
        assert len(chosen) == capacity and all(
            a + b == width for a, b in zip(chosen, reversed(chosen))
        )
        results.append(
            dict(
                width=width,
                preferred=5,
                alternatives=feasible,
                selected=chosen,
                outcome="infeasible"
                if not chosen
                else "fallback"
                if len(chosen) < 5
                else "preferred",
            )
        )
    spans = {}
    for phrase in (
        "five",
        "unless",
        "overlap",
        "as many as possible",
        "preserving symmetry",
    ):
        start = text.index(phrase)
        spans[phrase] = [start, start + len(phrase)]
    return dict(
        source=text,
        spans=spans,
        graph=g,
        origin="authored typed binding",
        assumptions=["single centred row", "radius 11", "gap 2", "positive count"],
        results=results,
    )


def translate(text):
    tokens = text.lower().rstrip(".").split()
    if not tokens:
        return text
    if tokens[0] in ("zeichne", "dibuja") and len(tokens) == 4:
        verb, n, a, b = tokens
        number = {"drei": "3", "tres": "3", "f\u00fcnf": "5", "cinco": "5"}.get(n)
        color = {"rote": "red", "rojas": "red", "blaue": "blue", "azules": "blue"}.get(
            a if verb == "zeichne" else b
        )
        if number and color and (b if verb == "zeichne" else a) in ("blumen", "flores"):
            return f"draw {number} {color} flowers"
    return text


def paraphrase():
    rows = []
    for text in (
        "Draw five red flowers.",
        "Five red flowers should be drawn.",
        "Could you please paint five red flowers?",
        "Zeichne f\u00fcnf rote Blumen.",
        "Dibuja cinco flores rojas.",
    ):
        r = guarded(translate(text), scene())
        rows.append([text, r["spec"]])
    return rows


def pairs():
    out = []
    for left, right in [
        ("check for exactly 3 red flowers", "check for at least 3 red flowers"),
        ("check for at most 3 red flowers", "check for at least 3 red flowers"),
        ("count red flowers", "count blue flowers"),
        ("count flowers except red flowers", "count red flowers"),
        ("count red flowers before marker zero", "count red flowers after marker zero"),
        (
            "count red flowers left of marker zero",
            "count red flowers right of marker zero",
        ),
        (
            "count red flowers if there are at least 5 flowers",
            "count red flowers if there are at least 6 flowers",
        ),
        ("check for no red flowers", "check for at least 1 red flowers"),
        ("convert 3 m to cm", "convert 3 min to s"),
        ("draw 3 red flowers", "count red flowers"),
    ]:
        readings = []
        for s in (scene(), dict(scene(), objects=[("red", i, i) for i in range(5)])):
            readings.append([guarded(q, s)["value"] for q in (left, right)])
        out.append(dict(pair=[left, right], readings=readings))
    return out


def diagnose(text):
    if re.fullmatch(
        r"draw exactly (\d+) red flowers and at most (\d+) red flowers", text.lower()
    ):
        lo, hi = map(int, re.findall(r"\d+", text))
        return dict(
            source=text, contradiction=lo > hi, requirements=[lo, hi], authority=[]
        )
    return guarded(text, scene())
