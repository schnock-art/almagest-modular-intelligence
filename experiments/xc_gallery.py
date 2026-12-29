# SPDX-License-Identifier: MPL-2.0
"""The Garden Beyond the Map. Trusted, locally generated O1 scenes only."""

import json
from math import tau, sin, cos
from time import perf_counter_ns as clock
from f12_gallery import (
    paper,
    disk,
    curve,
    mark,
    svg,
    raster,
    INK,
    BLUE,
    RED,
    GOLD,
    WHITE,
)
from i_study import send
from m314_store import ROOT, digest
from xc_world import worlds, rng
from xc_witness import recover, D

DEST = ROOT / "docs/x11-gallery"


def flower(marks, phase):
    bg, edge, leaf, vein = [
        (WHITE, INK, BLUE, GOLD),
        (INK, GOLD, RED, WHITE),
        (BLUE, WHITE, INK, GOLD),
        (GOLD, INK, WHITE, BLUE),
        (INK, WHITE, BLUE, GOLD),
        (WHITE, BLUE, GOLD, RED),
    ][phase]
    art = paper(bg)
    for r in (118, 122):
        art.append(disk(128, 128, r, "none", edge, 1))
    for i in D:
        angle = (i - 2) * tau / 8
        bend = 12 * sin(phase + 2 * i) + 5 * phase - 11
        x, y = 128 + 97 * cos(angle), 128 + 97 * sin(angle)
        length = 90 if marks[i] else 65
        for a, l, w, b, col in [
            (angle + 0.39, 104, 12, -bend, vein),
            (angle, length, 23, bend, leaf),
            (angle, length * 0.86, 12, bend * 0.86, bg),
            (angle, length * 0.75, 4, bend * 0.75, edge),
        ]:
            art.append(mark("polygon", curve(128, 128, a, l, w, b), col, edge, 1))
        art.append(disk(x, y, 13 if marks[i] > 1 else 10, edge, bg, 1))
        art.append(disk(x, y, 6, RED if marks[i] else BLUE, WHITE, 1))
        if marks[i] > 1:
            art.append(disk(x, y, 10, "none", GOLD, 2))
    for r, col in ((24, edge), (21, bg), (16, vein), (10, leaf), (5, edge)):
        art.append(disk(128, 128, r, col))
    blob = svg(art)
    pixels = raster(blob)
    read = []
    for j in D:
        a = tau * j / 8
        actual = tuple(pixels[round(128 - 97 * cos(a)), round(128 + 97 * sin(a))])
        read.append(((36, 75, 192), (211, 39, 72)).index(actual))
    assert read == list(map(bool, marks))
    return blob, read


def story():
    start = clock()
    n = 17890
    _, t, base, w = next(x for x in worlds(n) if x[0] == "hidden")
    order = [i for i in D if i != t]
    rng(n, "questions").shuffle(order)
    hist = [w.count(i) for i in D]

    def investigate(world):
        return recover(
            t,
            base,
            order,
            world.__getitem__,
            lambda: len(set(world)),
            lambda: [world.count(i) for i in D],
            "priced",
            9,
        )

    familiar = investigate(D)
    answer, call, checks, reason = investigate(w)
    assert familiar[0] == t and not familiar[1] and call and answer == w[t] != t
    memory = dict(checks)
    memory[t] = answer
    assert tuple(memory[i] for i in D) == w
    later = [t, (t + 2) % 8, (t + 5) % 8]

    def counts(values):
        return [values.count(i) for i in D]

    panels = dict(
        familiar=counts([familiar[0]]),
        impossible=counts([m[t] for m in base]),
        question=counts([i for i, _ in checks[:4]]),
        perspective=hist,
        revised=counts([answer]),
        independent=counts([memory[i] for i in later]),
    )
    assert panels["independent"] == counts([w[i] for i in later])
    info = dict(
        intention="Locate the bloom under the hidden transport",
        target=t,
        ordinary=base,
        assumption="outputs form a permutation",
        familiar=familiar,
        observations=checks,
        alternatives=["assume bijection", "seven checks and occupancy witness"],
        price=9,
        distinct=len(set(w)),
        consulted=call,
        source="Iris passive counts",
        witness=hist,
        conclusion=reason,
        retained=[memory[i] for i in D],
        later=later,
        panels={},
    )
    blobs = {}
    for j, (name, marks) in enumerate(panels.items()):
        blob, visible = flower(marks, j)
        info["panels"][name] = dict(counts=marks, visible=visible, digest=digest(blob))
        blobs[name] = blob
    info["wall_ns"] = clock() - start
    return info, blobs


def gallery(write=False):
    data, blobs = story()
    path = DEST / "history.json"
    if write:
        DEST.mkdir(exist_ok=True)
        for k, b in blobs.items():
            _, actual = send(["xc", k], b)
            with (DEST / (k + ".svg")).open("xb") as stream:
                stream.write(actual)
        with path.open("x") as f:
            json.dump(data, f, indent=2)
    for k, b in blobs.items():
        if (DEST / (k + ".svg")).read_bytes() != b:
            raise ValueError("altered gallery")
    old = json.loads(path.read_text())
    data.pop("wall_ns")
    old.pop("wall_ns")
    if old != json.loads(json.dumps(data)):
        raise ValueError("altered history")
    return data
