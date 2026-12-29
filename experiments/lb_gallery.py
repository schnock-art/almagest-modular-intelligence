# SPDX-License-Identifier: MPL-2.0
"""Seventeenth exhibition. Only render our own regenerated geometry."""

import json
from math import sin, cos, tau
from time import perf_counter_ns
from f12_gallery import (
    paper,
    disk,
    curve,
    mark,
    svg,
    raster,
    INK,
    GOLD,
    WHITE,
    RED,
    BLUE,
    np,
)
from i_study import send
from m314_store import ROOT, digest
from lb_identity import gardens, readings

DEST = ROOT / "docs/l4b-gallery"
SCENES = [[0], [1], [2], [3], [4], [5], [6], [5, 7], [5, 6, 7], [8], [8]]


def plate(states, ids, no):
    bg, line = (INK, GOLD) if no in (0, 4, 5, 7, 8, 10) else (WHITE, INK)
    marks = paper(bg) + [mark("rect", [7, 7, 242, 242], "none", line, 1)]
    centres = []
    for j, index in enumerate(ids):
        s = states[index]
        cy = 128 + (j - (len(ids) - 1) / 2) * 76
        ring = s["layout"] == "ring" and len(ids) == 1
        if ring:
            for radius in (31, 36, 78, 110):
                marks.append(disk(128, 128, radius, "none", line, 1))
        else:
            marks.append(mark("rect", [18, cy - 1, 220, 2], line))
        for i, (part, c) in enumerate(zip(s["parts"], s["colors"], strict=True)):
            a = tau * (i / 5 - 0.25 + no / 55)
            x, y = (
                (128 + 78 * cos(a), 128 + 78 * sin(a))
                if ring
                else (40 + 44 * i, cy + (-1) ** i * (12 if len(ids) > 1 else 32))
            )
            old = part in states[0]["parts"]
            size = 29 if ring else 21
            if len(ids) == 1:
                marks.append(
                    mark(
                        "polygon",
                        curve(
                            x,
                            y,
                            a + tau / 2 if ring else (-1) ** (i + 1) * tau / 4,
                            45 if ring else 76,
                            5,
                            10,
                        ),
                        line,
                    )
                )
            petals = 8 if len(ids) == 1 else 3 if len(ids) == 2 else 2
            for k in range(petals):
                marks.append(
                    mark(
                        "polygon",
                        curve(
                            x,
                            y,
                            a + tau * k / petals,
                            size,
                            size * 0.19,
                            4 if old else -4,
                        ),
                        dict(red=RED, blue=BLUE, gold=GOLD)[c],
                        line,
                        1,
                    )
                )
            marks.append(disk(x, y, 5, WHITE if old else BLUE, INK, 1))
            centres.append([index, part, round(x), round(y), old])
    if ring:
        for i in range(5):
            a = tau * (i / 5 - 0.25)
            marks.append(
                disk(
                    128 + 17 * cos(a),
                    128 + 17 * sin(a),
                    4,
                    line if states[index]["parts"][i] in states[0]["parts"] else BLUE,
                )
            )
    return svg(marks), centres


def gallery(write=False):
    DEST.mkdir(exist_ok=True)
    states = gardens(580000)
    history = dict(
        states=states, interpretations=readings(states), panels=[], permissions=[]
    )
    times = []
    for i, ids in enumerate(SCENES):
        start = perf_counter_ns()
        blob, points = plate(states, ids, i)
        name = f"garden{i:02}"
        path = DEST / (name + ".svg")
        if write:
            _, data = send(["lb", name], blob)
            with path.open("xb") as f:
                f.write(data)
        if path.read_bytes() != blob:
            raise ValueError("art integrity")
        rgb = raster(blob)
        seen = [
            bool(np.array_equal(rgb[y, x], list(bytes.fromhex(WHITE[1:]))))
            for _, _, x, y, _ in points
        ]
        if seen != [p[-1] for p in points]:
            raise ValueError("centre observation")
        history["panels"].append(
            dict(
                name=name,
                projects=ids,
                centres=points,
                original_marks=seen,
                digest=digest(blob),
            )
        )
        times.append(perf_counter_ns() - start)
    path = DEST / "history.json"
    if write:
        with path.open("x") as f:
            json.dump(dict(history, build_check_ns=times), f, indent=2)
    prior = json.loads(path.read_text())
    if len(prior.pop("build_check_ns")) != len(times) or prior != json.loads(
        json.dumps(history)
    ):
        raise ValueError("art history")
    return dict(
        directory=str(DEST),
        original_marks=[sum(p["original_marks"]) for p in history["panels"]],
    )
