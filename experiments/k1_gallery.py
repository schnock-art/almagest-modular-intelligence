"""Ninth exhibition. The SVGs are entirely deterministic O1 marks."""

from pathlib import Path
from k1_cli import example
from k1_core import np
from i_studio import mark, svg, raster, polygon, INK, WHITE, RED, BLUE
from o1_art import GOLD
from i_study import send
import math

ROOT = Path(__file__).resolve().parents[1] / "docs/k1-gallery"


def base():
    return [mark("rect", [0, 0, 256, 256], INK)] + [
        mark("circle", [128, 128, r], "none", BLUE, 1) for r in (36, 72, 108)
    ]


def field(x):
    # Centre in the first two coordinates. Uniform scalar fit per panel.
    a = x[:, :2] - x[:, :2].mean(0)
    p = 128 + 104 * a / np.linalg.norm(a, axis=1).max()
    scene = base()
    for i, j in enumerate(p[:-1]):
        scene.append(mark("line", [*p[-1].tolist(), *j.tolist()], "none", BLUE, 2))
    for i, j in enumerate(p[:-1]):
        v = j.tolist()
        c = GOLD if i < 8 else RED
        scene.extend(
            [
                mark("circle", [*v, 8], INK, c, 1),
                mark("polygon", polygon(*v, 5, 3 + i % 4, -math.pi / 2), c),
            ]
        )
    scene.append(mark("polygon", polygon(*p[-1].tolist(), 10, 4, 0), WHITE, INK, 1))
    return svg(scene)


def radial(profiles, count=12, wrong=False):
    scene = base()

    def point(i, r):
        angle = i * math.tau / 12 - math.pi / 2
        return [128 + r * math.cos(angle), 128 + r * math.sin(angle)]

    for i in range(12):
        scene.append(mark("line", point(i, 10) + point(i, 110), "none", BLUE, 1))
        if i < count:
            scene.append(mark("circle", point(i, 115) + [3], GOLD if i < 8 else RED))
    for j, values in enumerate(profiles):
        if wrong and j:
            values = values[::-1]
        points = [point(i, 62 + 45 * float(v)) for i, v in enumerate(values[:count])]
        color = WHITE if j == 0 else GOLD
        scene.append(
            mark(
                "polyline",
                sum(points + ([points[0]] if count == 12 else []), []),
                "none",
                color,
                2,
            )
        )
        for v in points:
            scene.append(mark("circle", v + [5 - j * 2], color))
    scene.append(mark("polygon", polygon(128, 128, 7, 4, 0), RED))
    return svg(scene)


def gallery(publish=False):
    report, codes, profiles = example()
    panels = {
        "donor": field(codes[0]),
        "recipient": field(codes[1]),
        "initial": radial(profiles, 8),
        "aligned": radial(profiles),
        "reversed": radial(profiles, wrong=True),
    }
    for name, blob in panels.items():
        dest = ROOT / (name + ".svg")
        if publish:
            ROOT.mkdir(exist_ok=True)
            _, actual = send(["relative", name], blob)
            with dest.open("xb") as f:
                f.write(actual)
        assert dest.read_bytes() == blob and raster(blob).shape[:2] == (256, 256)
    return {
        k: report[k]
        for k in (
            "seed",
            "query",
            "chosen",
            "similarities",
            "decisions",
            "truth",
            "validation",
            "state",
        )
    }
