# SPDX-License-Identifier: MPL-2.0
"""The Garden That Had Yet to Be Imagined. O1 geometry, local previews only."""

from math import cos, sin, tau
from time import perf_counter_ns
import json
from f12_gallery import (
    curve,
    paper,
    mark,
    disk,
    svg,
    raster,
    RED,
    INK,
    BLUE,
    GOLD,
    WHITE,
    cv,
    np,
)
from m314_store import ROOT, digest
from i_study import send
from lc_preference import play

DEST = ROOT / "docs/l4c-gallery"


def design(index):
    # Ordered by amount of wind. Alternate reflective and dark grounds.
    t = index / 7
    ground, accent, petal, shadow = [
        (INK, GOLD, RED, BLUE),
        (BLUE, GOLD, INK, RED),
        (RED, INK, GOLD, BLUE),
        (INK, RED, BLUE, GOLD),
    ][index % 4]
    marks = paper(ground)
    for radius in (112, 35):
        marks.append(disk(128, 128, radius, "none", accent, 1))
    for j in range(5):
        a = tau * (j / 5 - 0.25) + t * 0.65
        r = 72 + 12 * t * sin(3 * a)
        x, y = 128 + r * cos(a), 128 + r * sin(a)
        marks.append(mark("polygon", curve(128, 128, a, r, 4, 20 * t), accent))
        marks.append(
            mark(
                "polygon",
                curve(128, 128, a + 0.35, 100, 11, -16 + 27 * t),
                shadow,
                accent,
                1,
            )
        )
        for k in range(7):
            theta = a + tau * k / 7
            length = 28 + 6 * cos(theta * 3 + t * tau)
            marks.append(
                mark(
                    "polygon",
                    curve(x, y, theta, length, 7, 9 * t),
                    petal if k % 3 else shadow,
                    accent,
                    1,
                )
            )
        marks.extend([disk(x, y, 8, ground, accent, 1), disk(x, y, 4, WHITE)])
    for j in range(5):
        a = tau * j / 5 + t
        marks.append(mark("polygon", curve(128, 128, a, 23, 5, 9), accent))
    marks.append(disk(128, 128, 6, shadow, accent, 1))
    return svg(marks)


def inspect(blob):
    image = raster(blob)
    mask = np.all(image[:, :, :3] > 245, axis=2).astype("uint8")
    _, _, stats, centres = cv.connectedComponentsWithStats(mask)
    return [
        list(map(float, p)) for p, s in zip(centres[1:], stats[1:]) if 25 <= s[4] <= 65
    ]


def collaborate(choices):
    live = list(range(8))
    history = []
    for token in choices:
        if token == "reset":
            live = list(range(8))
            history.append("reset")
            continue
        if token == "reject":
            return dict(status="rejected", history=history, permissions=[])
        if token not in ("left", "right") or len(live) < 2:
            raise ValueError("choose left, right, reset or reject")
        a, b = live[0], live[-1]
        pick = a if token == "left" else b
        history.append([a, b, pick])
        live = [i for i in live if min((a, b), key=lambda j: (abs(i - j), j)) == pick]
    return dict(
        history=history,
        remaining=live,
        previews=[str(DEST / f"wind{i}.svg") for i in sorted({live[0], live[-1]})],
        permissions=[],
        status="preview" if len(live) == 1 else "compare",
    )


def gallery(write=False):
    DEST.mkdir(exist_ok=True)
    plates = []
    times = []
    for i in range(8):
        t = perf_counter_ns()
        blob = design(i)
        path = DEST / f"wind{i}.svg"
        if write:
            _, data = send(["lc", i], blob)
            with path.open("xb") as f:
                f.write(data)
        if path.read_bytes() != blob:
            raise ValueError("altered plate")
        centres = inspect(blob)
        if len(centres) != 5:
            raise ValueError("flower centres")
        plates.append(
            dict(id=i, digest=digest(blob), measured_centres=centres, wind=i / 7)
        )
        times.append(perf_counter_ns() - t)
    history = dict(
        plates=plates,
        original="Five flowers, but I am not sure how restless the garden should feel.",
        unnecessary="How many flowers?",
        question="Which sweep of the petals feels closer?",
        simulation=play(660000, "informative", "develop"),
        script=collaborate(["left", "reset", "right", "left", "right"])["history"],
        final=collaborate(["right", "left", "right"])["remaining"],
        permissions=[],
    )
    p = DEST / "history.json"
    if write:
        with p.open("x") as f:
            json.dump(dict(history, build_ns=times), f, indent=2)
    record = json.loads(p.read_text())
    if len(record.pop("build_ns")) != 8 or record != history:
        raise ValueError("gallery record")
    return dict(
        verified=len(plates), final=history["final"], local=str(DEST / "studio.html")
    )
