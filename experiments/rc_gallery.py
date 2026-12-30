# SPDX-License-Identifier: MPL-2.0
"""The Garden I Didn't Mean. Scripted exhibition with actual passive role traces."""

from math import tau, cos, sin
from time import perf_counter_ns
import json
from f12_gallery import (
    paper,
    disk,
    curve,
    mark,
    svg,
    raster,
    RED,
    BLUE,
    GOLD,
    WHITE,
    INK,
    np,
    cv,
)
from m314_store import ROOT, digest
from i_study import send
from rc_roles import parse, baseline
from rc_state import history, membership

DEST = ROOT / "docs/l4c1-gallery"
GARDEN = ["red", "blue", "red", "blue", "blue"]


def plate(colours, chosen, phase):
    marks = paper(INK)
    for radius in (116, 110, 74, 35):
        marks.append(disk(128, 128, radius, "none", GOLD, 1))
    for i, colour in enumerate(colours):
        a = tau * (i / 5 - 0.25)
        x, y = 128 + 74 * cos(a), 128 + 74 * sin(a)
        accent = WHITE if i in chosen else GOLD
        marks.append(mark("polygon", curve(128, 128, a, 74, 5, 16), GOLD))
        marks.append(
            mark(
                "polygon", curve(128, 128, a + 0.51, 104, 9, phase * 8), INK, accent, 1
            )
        )
        if i in chosen:
            marks.append(disk(x, y, 33, "none", WHITE, 2))
        for j in range(7):
            angle = a + tau * j / 7 + phase * 0.25
            marks.append(
                mark(
                    "polygon",
                    curve(x, y, angle, 28 + 3 * sin(angle * 3), 7, phase * 8),
                    RED if colour == "red" else BLUE,
                    accent,
                    1,
                )
            )
        marks.append(disk(x, y, 6, WHITE if i in chosen else GOLD, INK, 1))
    for j in range(4):
        marks.append(
            mark("polygon", curve(128, 128, tau * j / 4 + phase, 28, 7, 6), WHITE)
        )
    return svg(marks)


def observe(blob):
    pixels = raster(blob)

    def mask(colour):
        return np.all(pixels == list(bytes.fromhex(colour[1:])), axis=2)

    _, _, stats, centres = cv.connectedComponentsWithStats(mask(WHITE).astype("uint8"))
    selected = []
    for p, s in zip(centres[1:], stats[1:]):
        x, y = p
        if 55 < s[4] < 125 and (x - 128) ** 2 + (y - 128) ** 2 > 2500:
            from math import atan2

            selected.append(round(5 * (atan2(y - 128, x - 128) / tau + 0.25)) % 5)
    palette = []
    for i in range(5):
        a = tau * (i / 5 - 0.25)
        x, y = round(128 + 74 * cos(a)), round(128 + 74 * sin(a))
        counts = [
            int(mask(c)[y - 23 : y + 23, x - 23 : x + 23].sum()) for c in (RED, BLUE)
        ]
        if max(counts) < 100:
            raise ValueError("missing bloom")
        palette.append("red" if counts[0] > counts[1] else "blue")
    return palette, sorted(selected)


def parallel():
    return [
        history([prefix + " blue"], trace=True)[0]
        for prefix in ("I observed", "I meant", "I now prefer")
    ]


def gallery(write=False):
    DEST.mkdir(exist_ok=True)
    t = "Select blue and protect red."
    p = parse(t, "standalone")
    actual = membership(p, GARDEN, True)
    assert actual == dict(selected=[1, 3, 4], protected=[0, 2])
    wrong = [i for i, x in enumerate(GARDEN) if x == baseline(t, "last")]
    final = ["red", "blue", "red", "red", "blue"]
    seq = [
        ("commission", GARDEN, [], 0),
        ("mistake", GARDEN, wrong, 1),
        ("repair", GARDEN, actual["selected"], -1),
        ("agreement", ["blue"] * 5, [], 0.3),
        ("change", GARDEN, [3], 0.5),
        ("final", final, [3], -0.5),
    ]
    out = []
    times = []
    for name, colours, ids, phase in seq:
        start = perf_counter_ns()
        blob = plate(colours, ids, phase)
        path = DEST / (name + ".svg")
        if write:
            _, data = send(["rc", name], blob)
            with path.open("xb") as f:
                f.write(data)
        if path.read_bytes() != blob:
            raise ValueError("altered gallery")
        seen = observe(blob)
        if seen != (colours, ids):
            raise ValueError((name, seen))
        out.append(
            dict(name=name, digest=digest(blob), palette=seen[0], selection=seen[1])
        )
        times.append(perf_counter_ns() - start)
    log = dict(
        plates=out,
        request=p,
        misread=wrong,
        correction=parse("Red. Actually, blue."),
        parallel=parallel(),
        new_intention="Only recolour the fourth flower red.",
        preserved=[0, 1, 2, 4],
        permissions=[],
    )
    path = DEST / "history.json"
    if write:
        with path.open("x") as f:
            json.dump(dict(log, build_ns=times), f, indent=2)
    data = json.loads(path.read_text())
    if len(data.pop("build_ns")) != len(seq) or data != json.loads(json.dumps(log)):
        raise ValueError("gallery history")
    return dict(verified=len(out), final=out[-1], path=str(DEST))
