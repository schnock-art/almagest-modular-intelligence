"""Procedural overprints on the sealed I1 primitives. No labels here."""

import math, random
from i_studio import (
    brief,
    pool,
    build,
    mark,
    geometry,
    sense,
    svg,
    raster,
    digest,
    encode,
    now,
    GOLD,
    RED,
    INK,
    BLUE,
    WHITE,
    cv,
)


def goal(seed, design, condition):
    rng = random.Random(seed + 671)
    kind = rng.choice(["wheel", "mirror", "tiles", "gasket"])
    n = rng.choice(
        dict(
            wheel=[7, 9, 11, 13, 15], tiles=[3, 4, 5], mirror=[4, 6, 7], gasket=[2, 3]
        )[kind]
    )
    g = brief(kind, n, seed)
    g.update(design=design, condition=condition, base=g["id"], schema="ami.i3.v1")
    g["id"] = digest(encode(g))
    return g


def proposals(g, k=16):
    if k not in [1, 2, 4, 8, 16, 32]:
        raise ValueError("budget")
    for batch in range((k + 7) // 8):
        rng = random.Random(g["seed"] + 541 + batch)
        for c in pool(dict(g, seed=g["seed"] + batch * 500000))[
            : min(8, k - 8 * batch)
        ]:
            yield dict(
                c,
                phase=rng.random() * math.tau,
                stroke=rng.choice([1, 2, 4, 6]),
                under=rng.random() < 0.42,
            )


def scene(g, c):
    s = build(g, c)
    if g["design"] == "plain":
        return s
    curves = []
    for j in range(3):
        xy = []
        for i in range(64):
            t = i / 63
            u = t * math.tau
            p = c["phase"] + j * math.tau / 3
            if g["design"] == "wave":
                x, y = 256 * t, 128 + 86 * math.sin(u + p)
            elif g["design"] == "knot":
                x, y = 128 + 108 * math.cos(3 * u + p), 128 + 96 * math.sin(2 * u + p)
            elif g["design"] == "vine":
                a = u * 1.7 + p
                r = 12 + 100 * t + 6 * math.sin(u * 7)
                x, y = 128 + r * math.cos(a), 128 + r * math.sin(a)
            else:
                raise ValueError("design")
            xy.extend([x, y])
        curves.append(
            mark("polyline", xy, "none", (WHITE, BLUE, WHITE)[j], c["stroke"])
        )
    return s[:1] + curves + s[1:] if c["under"] else s + curves


def eligible(g, c):
    return c["front"] and c["ink"] in (GOLD, RED) and c["radius"] >= g["min_radius"]


def frozen(g, cs):
    # Exact I1/I2 i_probe.analytic choice, including fallback.
    return next((i for i, c in enumerate(cs) if eligible(g, c)), 0)


def margin(g, c):
    return (
        eligible(g, c),
        c["under"] or g["design"] == "plain",
        c["radius"] - g["min_radius"],
        -c["stroke"],
    )


def preview(g, c):
    start = now()
    s = scene(g, c)
    b = svg(s)
    rgb = raster(b)
    if g["condition"] == "small":
        rgb = cv.resize(
            cv.resize(rgb, (128, 128), interpolation=cv.INTER_AREA), (256, 256)
        )
    obs = sense(rgb)
    width = obs["width"] - 2 * g["min_radius"]
    pix = obs["count"] == g["count"] and width >= -1
    good = geometry(g, s) and pix
    return dict(
        schema="ami.preview.v1",
        root=g["id"],
        sha=digest(b),
        hypothetical=True,
        observables=obs,
        valid=good,
        pixels=pix,
        safe=eligible(g, c),
        wide=c["radius"] > g["min_radius"],
        exposed=g["design"] != "plain" and not c["under"],
        small=g["condition"] == "small",
        ns=now() - start,
    )


def draw_garden(seed):
    rng = random.Random(seed)
    s = [mark("rect", [0, 0, 256, 256], INK)]

    def grow(x, y, a, length, depth, hue):
        u, v = x + length * math.cos(a), y + length * math.sin(a)
        s.append(mark("line", [x, y, u, v], "none", WHITE, depth + 1))
        if depth:
            for sign in [-1, 1]:
                grow(
                    u,
                    v,
                    a + sign * (0.49 + rng.uniform(-0.1, 0.1)),
                    length * 0.69,
                    depth - 1,
                    hue,
                )
        else:
            pts = []
            for i in range(20):
                t = i * math.pi / 10
                r = 13 if i % 2 == 0 else 6
                pts.extend([u + r * math.cos(t), v + r * math.sin(t)])
            s.extend(
                [mark("polygon", pts, hue, INK, 1), mark("circle", [u, v, 3], GOLD)]
            )

    for x, y, h in [(48, 232, BLUE), (208, 232, RED), (128, 182, RED)]:
        grow(x, y, -math.pi / 2, 69, 2, h)
    return svg(s)


def tapestry(seed):
    s = [mark("rect", [0, 0, 256, 256], INK)]
    for j in range(6):
        for i in range(10):
            t = (i + 0.5 * (j % 2)) * math.tau / 10
            r = 18 + 17 * j
            pts = []
            for dr, da in [(-14, 0), (0, -0.29), (16, 0), (0, 0.29)]:
                a = t + da + 0.18 * j
                pts.extend([128 + (r + dr) * math.cos(a), 128 + (r + dr) * math.sin(a)])
            s.append(
                mark(
                    "polygon", pts, (RED, BLUE, GOLD, WHITE)[(j + i + seed) % 4], INK, 2
                )
            )
    return svg(s)
