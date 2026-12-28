"""Bounded hypothetical studio. Reuse the sealed O1 encoder and authority."""

import random
from functools import lru_cache
from math import cos, dist, pi, sin
from time import perf_counter_ns as now

from o1_art import BLUE, GOLD, INK, RED, WHITE, cv, mark, np, raster, svg
from o1_ports import digest, encode, permit, publish


def polygon(x, y, r, n, t=0):
    return [
        v
        for i in range(n)
        for v in (x + r * cos(t + i * 2 * pi / n), y + r * sin(t + i * 2 * pi / n))
    ]


def points(kind, n):
    if not 1 <= n <= 20:
        raise ValueError("order")
    if kind == "wheel" and n >= 4:
        return tuple(
            (128 + 84 * cos(i * 2 * pi / n), 128 + 84 * sin(i * 2 * pi / n))
            for i in range(n)
        )
    if kind == "mirror" and n <= 8:
        return tuple(
            (128 + s * (32 + 15 * (i % 2)), 128 + 200 * ((i + 0.5) / n - 0.5))
            for i in range(n)
            for s in [-1, 1]
        )
    if kind == "tiles" and n <= 5:
        return tuple(
            ((i + 0.5) * 256 / n, (j + 0.5) * 256 / n)
            for i in range(n)
            for j in range(n)
        )
    if kind == "gasket" and n <= 3:
        tri = [((128, 12), (8, 228), (248, 228))]
        for _ in range(n):
            tri = [
                tuple(((x + a) / 2, (y + b) / 2) for x, y in t)
                for t in tri
                for a, b in t
            ]
        return tuple((sum(x for x, y in t) / 3, sum(y for x, y in t) / 3) for t in tri)
    raise ValueError("unsupported or excessive depth")


cached = lru_cache(maxsize=8)(points)


def brief(kind, n, seed):
    pts = points(kind, n)
    return dict(
        schema="ami.i.v1",
        kind=kind,
        n=n,
        seed=seed,
        count=len(pts),
        min_radius=4 + seed % 3,
        frame="256px down",
        revision=1,
        preferences="maximise bright area then minimise marks",
        required="regular repeated cells with centred separate gold or red cores on navy",
        id=digest(encode([kind, n, seed])),
    )


def pool(g):
    rng = random.Random(g["seed"])
    return [
        dict(
            radius=rng.randint(4, 10),
            ink=rng.choice([GOLD, RED, BLUE]),
            front=rng.random() > 0.22,
            angle=rng.choice([0, pi / 4]),
            sides=rng.choice([4, 6, 8]),
            offset=0,
        )
        for _ in range(8)
    ]


def build(g, c, reuse=False):
    t = now()
    pts = (cached if reuse else points)(g["kind"], g["n"])
    scene = [mark("rect", [0, 0, 256, 256], INK)]
    if g["kind"] == "wheel":
        scene.append(
            mark("polygon", polygon(128, 128, 52, g["n"], c["angle"]), INK, WHITE, 2)
        )
    for i, (x, y) in enumerate(pts):
        r = c["radius"]
        if g["kind"] == "tiles":
            a = 128 / g["n"]
            cell = mark("rect", [x - a, y - a, 2 * a, 2 * a], INK, WHITE, 1)
        else:
            size = (
                min(18, 112 / g["n"])
                if g["kind"] == "mirror"
                else (13 if g["kind"] == "gasket" else min(21, 238 / g["n"]))
            )
            cell = mark(
                "polygon",
                polygon(x, y, size, c["sides"], c["angle"] * (-1 if i % 2 else 1)),
                INK,
                WHITE,
                1,
            )
        core = mark("circle", [x + c["offset"], y, r], c["ink"])
        scene.extend([cell, core] if c["front"] else [core, cell])
    if len(scene) > 64 or now() - t > 500_000_000 or len(encode(scene)) > 65536:
        raise ValueError("scene budget")
    return scene


def geometry(g, s):
    cores = [a for tag, a, *_ in s if tag == "circle"]
    return len(cores) == g["count"] and all(
        dist(p, a[:2]) < 0.05
        and a[2] >= g["min_radius"]
        and min(*p, 256 - p[0], 256 - p[1]) > a[2]
        for p, a in zip(points(g["kind"], g["n"]), cores)
    )


def sense(rgb):
    a = rgb.astype(np.int16)
    mask = (a[:, :, 0] - a[:, :, 2] > 55).astype(np.uint8)
    n, _, boxes, _ = cv.connectedComponentsWithStats(mask)
    return dict(
        count=n - 1,
        area=int(mask.sum()),
        width=min([int(w) for x, y, w, h, z in boxes[1:]], default=0),
    )


def predict(g, c):
    start = now()
    s = build(g, c, True)
    shape = geometry(g, s)
    b = svg(s)
    rgb = raster(b)
    v = sense(rgb)
    pix = v["count"] == g["count"] and v["width"] >= 2 * g["min_radius"] - 1
    return dict(
        state="hypothetical",
        root=g["id"],
        candidate=c,
        revision=1,
        engine="resvg 256 white",
        uncertainty="other consumers untested",
        geometry=shape,
        pixels=pix,
        valid=shape and pix,
        observables=v,
        marks=len(s),
        bytes=len(b),
        sha=digest(b),
        ns=now() - start,
    )


def choose(g, ps, policy):
    idx = list(range(len(ps)))
    if policy == "random":
        return random.Random(g["seed"] + 91).choice(idx)
    if policy == "first":
        return 0
    if policy == "cheap":
        return min(idx, key=lambda i: ps[i]["candidate"]["sides"])
    if policy == "budget":
        idx = idx[:2]
    if (
        policy == "selective"
        and ps[0]["geometry"]
        and ps[0]["candidate"]["front"]
        and ps[0]["candidate"]["ink"] == GOLD
    ):
        return 0
    if policy == "geometry":
        return max(idx, key=lambda i: (ps[i]["geometry"], ps[i]["candidate"]["radius"]))
    return max(
        idx,
        key=lambda i: (
            ps[i]["pixels" if policy == "pixels" else "valid"],
            ps[i]["observables"]["area"],
            -ps[i]["marks"],
        ),
    )


def imagine(g, k=8):
    if k not in (1, 2, 4, 8):
        raise ValueError("candidate budget")
    ps = [predict(g, c) for c in pool(g)[:k]]
    selected = choose(g, ps, "combined")
    return dict(
        goal=g,
        predictions=ps,
        selected=selected,
        reason="lexicographic validity, visible area, fewer marks",
        support=0,
    )


def exhibit(g, c, name):
    ticket = permit(name, g["id"])
    if not name.endswith(".svg"):
        raise ValueError("SVG only")
    b = svg(build(g, c))
    actual = publish(ticket, b, lambda: g["id"])
    if b != actual:
        raise ValueError("changed publication")
    return actual


def art(kind):
    scene = [mark("rect", [0, 0, 256, 256], INK)]
    if kind == "bloom":
        for j, (outer, inner, col) in enumerate(
            [(116, 46, BLUE), (92, 32, RED), (65, 18, GOLD), (42, 9, WHITE)]
        ):
            for i in range(12):
                t = (i + j / 2) * pi / 6
                scene.append(
                    mark(
                        "polygon",
                        [
                            v
                            for r, u in [
                                (inner, 0),
                                (0.72 * outer, -0.24),
                                (outer, 0),
                                (0.72 * outer, 0.24),
                            ]
                            for v in (128 + r * cos(t + u), 128 + r * sin(t + u))
                        ],
                        col,
                        INK,
                        2,
                    )
                )
        scene.append(mark("circle", [128, 128, 16], GOLD, INK, 3))
    elif kind == "weave":
        for i in range(5):
            for j in range(6):
                x, y = i * 52, j * 44
                for k in (0, 1):
                    scene.append(
                        mark(
                            "polygon",
                            [x, y, x + 52, y + 44, x + 52 * k, y + 44 * (1 - k)],
                            (GOLD, RED, BLUE)[(i + j + k) % 3],
                            INK,
                            2,
                        )
                    )
    elif kind == "spiral":
        for i in range(9):
            scene.append(
                mark(
                    "polyline",
                    [
                        v
                        for j in range(64)
                        for t in [j / 63]
                        for v in (
                            128 + 114 * t * cos(i * 2 * pi / 9 + 6 * t),
                            128 + 114 * t * sin(i * 2 * pi / 9 + 6 * t),
                        )
                    ],
                    "none",
                    (GOLD, WHITE, RED)[i % 3],
                    3,
                )
            )
    elif kind == "tree":

        def fork(x, y, t, l, d):
            a, b = x + l * cos(t), y + l * sin(t)
            scene.append(
                mark("line", [x, y, a, b], "none", (RED, GOLD, WHITE)[d % 3], d + 1)
            )
            if d:
                for sign in (-1, 1):
                    fork(a, b, t + sign * 0.56, l * 0.70, d - 1)

        fork(128, 244, -pi / 2, 72, 5)
    else:
        raise ValueError(kind)
    return svg(scene)
