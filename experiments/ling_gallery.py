# SPDX-License-Identifier: MPL-2.0
"""Sixteenth exhibition. Original botanical constructions in the O1 mark vocabulary."""

from math import sin, cos, tau
import json
from f12_gallery import (
    paper,
    disk,
    curve,
    mark,
    svg,
    INK,
    BLUE,
    WHITE,
    RED,
    GOLD,
    raster,
)
from ling_cards import scene, translate
from ling_bind import guarded
from m314_store import ROOT, digest
from i_study import send

DEST = ROOT / "docs/l4a-gallery"


def plate(flags, theme):
    bg, stem, light = [
        (INK, GOLD, WHITE),
        (WHITE, INK, GOLD),
        (BLUE, WHITE, GOLD),
        (GOLD, INK, WHITE),
    ][theme % 4]
    art = paper(bg)
    art.append(mark("rect", [7, 7, 242, 242], "none", stem, 1))
    for radius in (88, 92, 104):
        art.append(disk(128, 111, radius, "none", stem, 1))
    centers = []
    for i, on in enumerate(flags):
        x = 128 + 44 * (i - (len(flags) - 1) / 2)
        y = 110 + 42 * cos(tau * i / 4) + 9 * sin(i * 2 + theme)
        centers.append((x, y))
        base = 128 + 14 * (i - (len(flags) - 1) / 2)
        art.append(mark("polyline", [base, 229, base, 200, x, y], "none", stem, 2))
        for side in (-1, 1):
            art.append(
                mark(
                    "polygon",
                    curve(
                        (x + base) / 2,
                        (y + 200) / 2,
                        -1.5 + side * 0.95,
                        28,
                        6,
                        side * 5,
                    ),
                    stem,
                )
            )
        for j in range(5):
            angle = tau * j / 5 + theme * 0.21 + i * 0.6
            art.append(
                mark(
                    "polygon",
                    curve(x, y, angle, 22 if on else 15, 7, 3),
                    RED if on else BLUE,
                    light,
                    1,
                )
            )
        art.append(disk(x, y, 7, RED if on else BLUE, WHITE, 2))
        art.append(disk(base, 232, 4, light))
    blob = svg(art)
    image = raster(blob)
    read = []
    for x, y in centers:
        rgb = tuple(image[round(y), round(x)])
        read.append(((36, 75, 192), (211, 39, 72)).index(rgb))
    assert read == list(map(int, flags))
    return blob, read


def gallery(write=False):
    if write:
        DEST.mkdir(exist_ok=True)
    history = {}
    for i, (name, text, expected) in enumerate(
        [
            ("direct", "Draw five red flowers.", 5),
            ("passive", "Five red flowers should be drawn.", 5),
            ("german", "Zeichne f\u00fcnf rote Blumen.", 5),
            ("spanish", "Dibuja cinco flores rojas.", 5),
            ("partial", "Draw three red flowers and preserve their fragrance.", 3),
            ("except", "Count flowers except red flowers.", 2),
            ("first", "Count red flowers left of it.", 1),
            ("resolved", "Count red flowers left of it.", 3),
            ("exact", "Check for exactly 3 red flowers.", 1),
            ("lower", "Check for at least 3 red flowers.", 3),
            ("upper", "Check for at most 3 red flowers.", 4),
            ("none", "Check for no red flowers.", 0),
        ]
    ):
        s = scene()
        if name == "first":
            s["anchors"] = [dict(x, visible=x["id"] == 0) for x in s["anchors"]]
        result = guarded(translate(text), s)
        y = result["value"]
        number = y[0] if isinstance(y, list) else y
        if type(y) == bool:
            # One position per possible red count 1..5. Last position tests the zero-count case for upper.
            counts = [1, 2, 3, 4, 5] if name != "upper" else [0, 1, 2, 3, 4]
            flags = []
            for count in counts:
                alt = dict(
                    s,
                    objects=[("red" if j < count else "blue", j, j) for j in range(5)],
                )
                flags.append(guarded(text, alt)["value"])
            result["count_axis"] = counts
            number = sum(flags)
        assert number == expected and (result["decision"] == "partial") == (
            name == "partial"
        )
        # Count charts are separate illustrations. A three-flower partial has three stems.
        if type(y) != bool:
            flags = (
                [True] * number
                if isinstance(y, list)
                else [j < number for j in range(5)]
            )
        blob, seen = plate(flags, i)
        assert sum(seen) == expected
        path = DEST / (name + ".svg")
        if write:
            _, actual = send(["ling", name], blob)
            with path.open("xb") as f:
                f.write(actual)
        if path.read_bytes() != blob:
            raise ValueError("gallery bytes")
        history[name] = dict(
            original=text, scene=s, trace=result, readback=seen, digest=digest(blob)
        )
    path = DEST / "history.json"
    if write:
        with path.open("x") as f:
            json.dump(history, f, indent=2)
    if json.loads(path.read_text()) != json.loads(json.dumps(history)):
        raise ValueError("history")
    return {k: v["readback"] for k, v in history.items()}
