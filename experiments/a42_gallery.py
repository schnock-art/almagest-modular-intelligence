"""One relationship, many manifestations. Render only independently recovered roles."""

import math
from pathlib import Path
from dataclasses import asdict
from i_studio import mark, svg, raster, BLUE, RED, WHITE, INK
from o1_art import GOLD
from i_study import send
from analog import mapping, validate, acquire
from analog_world import show, stream, direct

ROOT = Path(__file__).resolve().parents[1] / "docs/a42-gallery"
NAMES = ("arbor", "estuary", "circuit", "bottleneck")
# Rooted branches of unequal length eliminate role ambiguity.
LINKS = [(0, 1, 3), (0, 2, 3), (1, 3, 3), (2, 4, 1), (4, 5, 3)]
POINTS = [
    [(128, 224), (75, 143), (159, 153), (43, 76), (193, 98), (171, 35)],
    [(44, 34), (79, 108), (143, 59), (46, 206), (205, 133), (175, 221)],
    [(32, 128), (103, 64), (103, 191), (211, 64), (164, 191), (224, 191)],
]


def polygon(x, y, r, n, offset=0.0):
    return [
        v
        for i in range(n)
        for v in (
            x + r * math.cos(offset + math.tau * i / n),
            y + r * math.sin(offset + math.tau * i / n),
        )
    ]


def render(j, s, labels, role):
    pos = POINTS[min(j, 2)]
    xy = {u: pos[role[k]] for k, u in labels}
    scene = [mark("rect", [0, 0, 256, 256], INK)]
    for u, v, c in s.arcs:
        if s.reverse:
            u, v = v, u
        x, y = xy[u]
        a, b = xy[v]
        color = RED if c < s.limit else BLUE if j == 1 else GOLD
        if j < 2:
            path = [
                (x, y),
                (0.65 * x + 0.35 * a + 8, 0.65 * y + 0.35 * b),
                (0.35 * x + 0.65 * a - 6, 0.35 * y + 0.65 * b),
                (a, b),
            ]
        else:
            path = [(x, y), ((a + x) / 2, y), ((a + x) / 2, b), (a, b)]
        for p, q in zip(path, path[1:]):
            if p != q:
                scene.append(mark("line", [*p, *q], "none", color, 8 if j == 1 else 4))
        if c < s.limit:
            scene.append(mark("circle", [(x + a) / 2, y, 6], RED, WHITE, 2))
    for _, (x, y) in sorted(xy.items()):
        idx = pos.index((x, y))
        if j == 0:
            for sign in (-1, 1):
                scene.append(
                    mark(
                        "polygon",
                        [
                            x,
                            y,
                            x + sign * 18,
                            y - 6,
                            x + sign * 22,
                            y - 23,
                            x + sign * 5,
                            y - 16,
                        ],
                        BLUE,
                        GOLD,
                        1,
                    )
                )
        elif j == 1:
            scene.append(mark("circle", [x, y, 20], "none", BLUE, 2))
            scene.append(mark("circle", [x, y, 16], "none", WHITE, 1))
        else:
            scene.append(mark("rect", [x - 18, y - 18, 36, 36], BLUE, WHITE, 1))
            for d in [-10, 0, 10]:
                scene.append(
                    mark("line", [x + d, y + 18, x + d, y + 23], "none", GOLD, 2)
                )
        scene.append(mark("circle", [x, y, 13], INK, WHITE, 1))
        scene.append(
            mark(
                "polygon",
                polygon(x, y, 10, idx + 3, -math.pi / 2),
                GOLD if idx % 2 == 0 else WHITE,
            )
        )
        scene.append(mark("circle", [x, y, 4], RED if idx == 0 else BLUE))
    return svg(scene)


def gallery(write=False):
    source = show(LINKS, 6, stream(999000, "gallery"))
    # Annotate source by its own structural roles without using target permutation.

    from analog import Scene

    canonical = Scene(0, (0,) * 6, tuple(LINKS))
    role = dict(mapping(source, canonical, "whole")[0][0])
    report = {}
    for j, name in enumerate(NAMES):
        t = (
            source
            if j == 0
            else show(LINKS, 6, stream(999000 + j, "other"), j == 1, 2 if j == 3 else 1)
        )
        witnesses, _, cut = mapping(source, t, "whole")
        assert not cut and len(witnesses) == 1
        m = witnesses[0]
        b = render(j, t, m, role)
        dest = ROOT / (name + ".svg")
        if write:
            ROOT.mkdir(exist_ok=True)
            _, actual = send(["manifestation", name], b)
            with dest.open("xb") as f:
                f.write(actual)
        assert dest.read_bytes() == b and raster(b).shape[:2] == (256, 256)
        report[name] = dict(
            scene=asdict(t),
            mapping=m,
            count=direct(t, "spread"),
            valid=validate(acquire(source, "spread"), t, "spread", m),
        )
        assert report[name]["valid"] == (j != 3)
    return report
