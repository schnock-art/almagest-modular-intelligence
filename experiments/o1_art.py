"""Bounded constructive geometry. Pixel detector has no access to scene state."""

import re
import sys
from math import ceil, cos, dist, pi, sin, sqrt

from m314_store import ROOT

sys.path.insert(0, str(ROOT / "target/o1-lib"))
import cv2 as cv
import numpy as np
import resvg_py

if resvg_py.__version__ != "0.6.0":
    raise RuntimeError("rasterizer revision")
RED = "#d32748"
BLUE = "#244bc0"
INK = "#192d50"
GOLD = "#efa929"
WHITE = "#ffffff"
PALETTE = (RED, BLUE, INK, GOLD, WHITE, "none")
ATTR = {
    "circle": "cx cy r",
    "rect": "x y width height",
    "line": "x1 y1 x2 y2",
    "polygon": "points",
    "polyline": "points",
}


def mark(tag, args, fill=RED, stroke="none", width=0):
    return [tag, list(args), fill, stroke, width]


def svg(scene):
    if not 0 < len(scene) <= 64:
        raise ValueError("mark ceiling")
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256">']
    for i, (tag, args, fill, stroke, w) in enumerate(scene):
        keys = ATTR[tag].split()
        if (
            fill not in PALETTE
            or stroke not in PALETTE
            or type(w) != int
            or not 0 <= w <= 64
            or len(args) > 128
            or any(type(x) not in (float, int) or not -512 <= x <= 512 for x in args)
        ):
            raise ValueError("unsafe shape")
        values = [str(round(x, 4)) for x in args]
        if keys == ["points"]:
            values = [" ".join(values)]
        coords = " ".join(f'{k}="{v}"' for k, v in zip(keys, values, strict=True))
        parts.append(
            f'<{tag} id="m{i}" {coords} fill="{fill}" stroke="{stroke}" stroke-width="{w}"/>'
        )
    return ("\n".join(parts) + "\n</svg>").encode()


def raster(b):
    # Call only on bytes identical to trusted passive serialization.
    png = resvg_py.svg_to_bytes(svg_string=b.decode(), background="white")
    return cv.imdecode(np.frombuffer(png, np.uint8), cv.IMREAD_COLOR)[:, :, ::-1]


def observe(rgb):
    a = rgb.astype(np.int16)
    mask = ((a[:, :, 0] - a[:, :, 1] > 90) & (a[:, :, 0] - a[:, :, 2] > 60)).astype(
        np.uint8
    )
    _, _, boxes, centres = cv.connectedComponentsWithStats(mask)
    return [
        [float(x + 0.5), float(y + 0.5), int(w), int(h)]
        for (x, y), (_, _, w, h, _) in zip(centres[1:], boxes[1:])
    ]


def polar(n, r, phase=-pi / 2):
    return [
        (128 + r * cos(phase + i * 2 * pi / n), 128 + r * sin(phase + i * 2 * pi / n))
        for i in range(n)
    ]


def layout(g, span):
    kind, n, r = g
    if kind == "orbit":
        return polar(n, span / 2)
    cols = {"row": n, "column": 1, "grid": ceil(sqrt(n)), "square": ceil(sqrt(n))}[kind]
    rows = ceil(n / cols)

    def axis(i, m):
        return 128 + span * (i / (m - 1) - 0.5) if m > 1 else 128

    return [(axis(i % cols, cols), axis(i // cols, rows)) for i in range(n)]


def feasible(g, pts):
    _, n, r = g
    return (
        len(pts) == n
        and all(22 + r <= v <= 234 - r for p in pts for v in p)
        and all(dist(p, q) >= 2 * r + 3 for i, p in enumerate(pts) for q in pts[:i])
    )


def construct(g, mode="solve", coords=None):
    kind, n, r = g
    if not 1 <= n <= 32 or not 2 <= r <= 100:
        raise ValueError("outside capability")
    if mode == "explicit":
        pts = coords
    elif mode == "authored":
        pts = layout(g, 160)
    elif mode == "compose":
        # Search dependencies from available descriptors.
        facts = {"goal": g}
        ops = [
            ("positions", "marks", lambda p: [mark("circle", (*xy, r)) for xy in p]),
            (
                "angles",
                "positions",
                lambda a: [(128 + 82 * cos(t), 128 + 82 * sin(t)) for t in a],
            ),
            (
                "goal",
                "angles" if kind == "orbit" else "positions",
                lambda x: (
                    [i * 2 * pi / n for i in range(n)]
                    if kind == "orbit"
                    else layout(x, 164)
                ),
            ),
        ]
        while "marks" not in facts:
            a, b, fn = next(e for e in ops if e[0] in facts and e[1] not in facts)
            facts[b] = fn(facts[a])
        pts = [m[1][:2] for m in facts["marks"]]
    else:
        pts = next((p for s in range(176, 0, -4) if feasible(g, p := layout(g, s))), [])
    if not feasible(g, pts):
        raise ValueError("no feasible layout found")
    return [mark("rect", [18, 18, 220, 220], WHITE, BLUE, 4)] + [
        mark("circle", (*p, r)) for p in pts
    ]


def perturb(scene, fault):
    a = scene[1]
    if fault == "outside":
        a[1][0] = 12
    elif fault == "stroke":
        a[3:] = [RED, 52]
    elif fault == "collision":
        a[1][:2] = scene[2][1][:2]
    elif fault == "hidden":
        scene.append(mark("circle", a[1], WHITE))
    elif fault == "faint":
        a[2] = "#ffffff"
    elif fault == "hue":
        a[2] = GOLD
    elif fault == "missing":
        scene.pop()
    elif fault == "clip":
        a[1][1] = 0
    elif fault != "clean":
        raise ValueError(fault)
    return scene


def flags(g, s, obs):
    pts = [a[:2] for tag, a, *_ in s if tag == "circle"]
    geom = not feasible(g, pts)
    r = g[2]
    pixel = not feasible(g, [p[:2] for p in obs]) or any(
        max(abs(w - 2 * r), abs(h - 2 * r)) > 2 for x, y, w, h in obs
    )
    return geom, pixel


def repair(g, s, obs, policy):
    if policy == "fresh":
        return construct(g, "authored")
    if policy == "blind":
        return [s[0]] + s[2:] + [s[1]]
    # Recompute intended slots, preserve existing supported layers.
    # A missing visual component cannot tell us which occluder to remove.
    pts = layout(g, 176)
    out = s.copy()
    if policy in ("geometry", "combined"):
        out = out[: 1 + len(pts)]
    for i, xy in enumerate(pts, 1):
        geo = i >= len(s) or dist(s[i][1][:2], xy) > 1
        nearby = [p for p in obs if dist(xy, p[:2]) < 1]
        visual = len(nearby) != 1 or not any(
            dist(xy, p[:2]) < 1
            and abs(p[2] - 2 * g[2]) <= 2
            and abs(p[3] - 2 * g[2]) <= 2
            for p in nearby
        )
        if (policy != "pixels" and geo) or (policy != "geometry" and visual):
            out[i : i + 1] = [mark("circle", (*xy, g[2]))]
    return out


def parse(q):
    words = "zero one two three four five six seven eight nine ten".split()
    q = " ".join(q.lower().rstrip("?.").split())
    for i, w in enumerate(words):
        q = re.sub(r"\b" + w + r"\b", str(i), q)
    m = re.fullmatch(
        r"(?:draw|arrange|place) (\d{1,2}) red circles (inside a blue square without overlapping|in a row|in a column|in a grid|around a circle)",
        q,
    )
    if m:
        n = int(m[1])
        return (
            dict(
                zip(
                    ["inside", "in a row", "in a column", "in a grid", "around"],
                    ["square", "row", "column", "grid", "orbit"],
                )
            ).get(m[2], "square" if m[2].startswith("inside") else "orbit"),
            n,
            6 + n % 3,
        )
    m = re.fullmatch(r"draw (\d{1,2}) concentric circles", q)
    if m:
        return ("rings", int(m[1]), 0)
    m = re.fullmatch(
        r"place (\d{1,2}) equally spaced points around a circle and connect consecutive points",
        q,
    )
    if m:
        return ("network", int(m[1]), 0)
    if q == "draw a graph of the supplied numerical values":
        return ("plot", 3, 0)
    if q == "highlight the objects that satisfy this condition":
        raise ValueError("clarify condition")
    raise ValueError("unsupported or ambiguous intention")


def gallery(g):
    kind, n, _ = g
    if not 1 <= n <= 24:
        raise ValueError("unsupported count")
    if kind == "rings":
        return [
            mark("circle", [128, 128, 105 * i / n], "none", (BLUE, RED, GOLD)[i % 3], 3)
            for i in range(n, 0, -1)
        ]
    if kind == "network" and n >= 3:
        pts = polar(n, 94)
        return [mark("polygon", sum(map(list, pts), []), "none", INK, 3)] + [
            mark("circle", (*p, 8), GOLD, INK, 2) for p in pts
        ]
    if kind == "plot":
        return [
            mark("line", [16, 128, 240, 128], "none", INK, 2),
            mark(
                "polyline",
                [
                    v
                    for i, y in enumerate([-3, 2, 7])
                    for v in (24 + i * 104, 128 - y * 13)
                ],
                "none",
                BLUE,
                4,
            ),
        ]
    if kind == "star":
        return [
            mark(
                "polygon",
                [
                    v
                    for pair in zip(polar(n, 110), polar(n, 50, -pi / 2 + pi / n))
                    for p in pair
                    for v in p
                ],
                GOLD,
                INK,
                4,
            )
        ]
    if kind == "motif":
        return [
            mark(
                "polygon",
                [
                    v
                    for p in ((0, -108), (22, -54), (0, -12), (-22, -54))
                    for v in (
                        128 + p[0] * cos(t) - p[1] * sin(t),
                        128 + p[0] * sin(t) + p[1] * cos(t),
                    )
                ],
                (BLUE, RED, GOLD)[i % 3],
                WHITE,
                2,
            )
            for i in range(n)
            for t in [2 * pi * i / n]
        ]
    return construct(g)
