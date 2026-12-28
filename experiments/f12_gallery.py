"""Between Order and Wildness. Reconstruct trusted bytes before any readback."""

from math import sin, cos, tau, pi, hypot
import json
from m314_store import ROOT, digest
from i_study import send
from f12_core import (
    rng,
    svg,
    mark,
    RED,
    BLUE,
    WHITE,
    GOLD,
    INK,
    raster,
    np,
    cv,
    ART,
    pool,
    valid,
    grades,
    choose,
    inspect,
    structure,
    aggregate,
)

DEST = ROOT / "docs/f12-gallery"


def disk(x, y, r, colour, edge="none", width=0):
    return mark("circle", [x, y, r], colour, edge, width)


def paper(col):
    return [mark("rect", [0, 0, 256, 256], col)]


def curve(x, y, angle, length, width, bend):
    # Taper both tips. A displaced midrib defines the local coordinate system.
    def point(t, side):
        u = t * length
        v = sin(pi * t) * (bend + side * width * (0.65 + 0.65 * t))
        return [
            x + cos(angle) * u - sin(angle) * v,
            y + sin(angle) * u + cos(angle) * v,
        ]

    return [
        z
        for side in (1, -1)
        for i in range(16)
        for z in point((i if side == 1 else 15 - i) / 15, side)
    ]


def bloom(seed, t, coherent=True, mode=0):
    bg, outline, petal, inner, heart = [
        (INK, GOLD, BLUE, RED, WHITE),
        (WHITE, INK, GOLD, RED, BLUE),
        (RED, WHITE, INK, BLUE, GOLD),
    ][mode]
    m = paper(bg) + [disk(128, 128, r, "none", outline, 1) for r in (114, 109, 74)]
    phase = rng(seed, "wind").uniform(0, tau)
    tips = []
    for i in range(12):
        s = rng(seed, "leaf", i)
        a = tau * i / 12 - pi / 2
        h = (
            (0.6 * sin(a * 3 + phase) + 0.4 * cos(2 * a - phase))
            if coherent
            else s.uniform(-1, 1)
        )
        length = 91 + t * 38 * h
        angle = a + t * 0.14 * s.uniform(-1, 1)
        bend = t * (17 * h + 11 * s.uniform(-1, 1))
        tips.append([128 + length * cos(angle), 128 + length * sin(angle)])
        m.append(
            mark("polygon", curve(128, 128, angle, length, 18, bend), petal, outline, 1)
        )
        m.append(
            mark("polygon", curve(128, 128, angle, length * 0.81, 9, bend * 0.7), inner)
        )
        m.append(
            mark(
                "polyline",
                curve(128, 128, angle, length * 0.9, 0, bend * 0.83)[:32],
                "none",
                outline,
                1,
            )
        )
        m.append(disk(128 + 103 * cos(a), 128 + 103 * sin(a), 2, heart))
    m.extend(
        [
            disk(128, 128, 28, bg, outline, 2),
            disk(128, 128, 18, inner),
            disk(128, 128, 8, heart),
        ]
    )
    return svg(m), tips


def tree(seed, mode):
    bg, moon, bark, leaf = [
        (INK, GOLD, WHITE, RED),
        (RED, WHITE, INK, GOLD),
        (BLUE, WHITE, INK, GOLD),
    ][mode]
    m = paper(bg) + [disk(128, 104, 87, moon), disk(128, 104, 92, "none", moon, 1)]

    def grow(x, y, a, length, d, path):
        s = rng(seed, "tree", path)
        bend = s.uniform(-0.18, 0.18) * length
        m.append(mark("polygon", curve(x, y, a, length, 2 + d * 0.85, bend), bark))
        u = x + length * cos(a)
        v = y + length * sin(a)
        if d:
            for sign in (-1, 1):
                grow(
                    u,
                    v,
                    a + sign * s.uniform(0.29, 0.79),
                    length * s.uniform(0.57, 0.8),
                    d - 1,
                    path + str(sign),
                )
        else:
            m.append(mark("polygon", curve(u, v, a, 17, 5, bend), leaf, bark, 1))

    grow(128, 232, -pi / 2, 65, 4, "r")
    for j in range(10):
        m.append(
            mark(
                "polyline",
                [
                    v
                    for i in range(40)
                    for v in (
                        i * 7,
                        218 + j * 4 + 6 * sin(i * 0.22 + j * 0.23) + 2 * sin(i * 0.6),
                    )
                ],
                "none",
                bark,
                1,
            )
        )
    return svg(m)


def metrics(blob):
    rgb = raster(blob)
    mask = np.any(rgb != rgb[0, 0], axis=2)
    y, x = np.where(mask)
    return dict(
        ink=float(mask.mean()),
        offset=hypot(x.mean() - 127.5, y.mean() - 127.5),
        half_turn=float(np.logical_xor(mask, mask[::-1, ::-1]).mean()),
        warm=float((rgb[:, :, 0] > rgb[:, :, 2]).mean()),
        edge=float(cv.Canny(rgb, 60, 120).mean() / 255),
        signature=digest(blob),
    )


def continuum(seed, coherent):
    rows = []
    base = raster(bloom(seed, 0, coherent)[0]).astype(float)
    for i in range(13):
        t = i / 6
        blob, tips = bloom(seed, t, coherent)
        obs = metrics(blob)
        distance = float(np.mean(abs(raster(blob) - base)))
        rows.append(
            dict(
                t=t,
                contained=all(0 <= v < 256 for xy in tips for v in xy),
                regularity=max(0, 1 - obs["half_turn"] * 4),
                distance=distance,
                **obs,
            )
        )
    return rows


def select(seed, target, op):
    ps = list(pool(seed, "aware"))
    gs = {i: grades(p, target) for i, p in enumerate(ps) if valid(5, p)}
    j = choose(gs, op)
    p = ps[j]
    from f12_core import points

    centres = points(5, p)
    marks = paper(INK)
    x, y = 128 + 120 * (p[0] - 0.5), 128 + 120 * (p[1] - 0.5)
    for r in (9, 14, 28 + 66 * p[2], 109, 113):
        marks.append(disk(x, y, r, "none", GOLD if r in (9, 109) else BLUE, 1))
    for i, (u, v) in enumerate(centres):
        marks.append(mark("line", [u, v, *centres[(i + 2) % 5]], "none", BLUE, 2))
        marks.append(disk(u, v, 22, INK, GOLD, 1))
    for i, ((u, v), k) in enumerate(zip(centres, structure(5, p))):
        for j in range(k):
            a = tau * (j / k + i / 5 + p[3])
            marks.append(
                mark("polygon", curve(u, v, a, 21, 5, 3), WHITE if j % 3 == 0 else GOLD)
            )
        marks.append(disk(u, v, 5, RED))
    blob = svg(marks)
    return blob, dict(
        seed=seed,
        target=target,
        op=op,
        index=j,
        parameters=p,
        structure=structure(5, p),
        scores=[aggregate(g, op).value for g in gs.values()],
        pixel=inspect(raster(blob), 5),
    )


def collection():
    panels = {}
    for i in range(3):
        panels[f"forest{i}"] = (tree(2400100 + i, i), dict(seed=2400100 + i, mode=i))
        panels[f"sibling{i}"] = (
            bloom(2400200 + i, 1, False, i)[0],
            dict(seed=2400200 + i, t=1, coherent=False, mode=i),
        )
    for i in (0, 2, 4, 6, 9, 12):
        panels[f"wind{i}"] = (bloom(2400300, i / 6)[0], dict(seed=2400300, t=i / 6))
    for i, t in enumerate(((0.4, 0.5, 0.28, 0.1), ART, (0.59, 0.5, 0.76, 0.9))):
        panels[f"intent{i}"] = select(2400400, t, "product")
    for op in ("min", "product", "weighted"):
        panels[op] = select(2400503, ART, op)
    return panels


def gallery(write=False):
    report = {}
    for name, (blob, meta) in collection().items():
        path = DEST / (name + ".svg")
        if write:
            _, data = send(["f12", name], blob)
            with path.open("xb") as f:
                f.write(data)
        if path.read_bytes() != blob:
            raise ValueError("changed artwork")
        report[name] = dict(**meta, **metrics(blob))
    log = DEST / "catalogue.json"
    data = json.dumps(report, indent=2)
    if write:
        with log.open("x") as f:
            f.write(data + "\n")
    if json.loads(log.read_text()) != json.loads(data):
        raise ValueError("catalogue")
    return list(report)
