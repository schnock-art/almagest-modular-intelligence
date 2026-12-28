"""Construction, mathematical choices and blind readback."""

from math import cos, sin, tau, dist, prod
from dataclasses import dataclass, replace
from f12_core import (
    rng,
    mark,
    svg,
    RED,
    BLUE,
    WHITE,
    INK,
    GOLD,
    cv,
    np,
    Concept,
    Reading,
)
from f12_gallery import disk, paper


@dataclass(frozen=True)
class Part:
    x: float
    y: float
    warm: bool
    phase: float


def span(g):
    return (
        (86 if g.layout == "row" else 50)
        if g.span == "near"
        else (108 if g.layout == "row" else 86)
        if g.span == "wide"
        else (96 if g.layout == "row" else 68)
    )


def build(g, seed, i=0, method="direct"):
    s = rng(seed, "proposal", i)
    n = g.count
    r = span(g)
    dx = dy = angle = 0
    if method == "free":
        n = s.randint(3, 6)
        r = s.uniform(32, 123)
        dx = s.uniform(-26, 26)
        dy = s.uniform(-26, 26)
    elif method in ("aware", "local", "coherent"):
        r = max(84 if g.layout == "row" else 45, min(109, r + s.uniform(-7, 7)))
        dx, dy = s.uniform(-2, 2), s.uniform(-2, 2)
    elif method == "grid":
        r = (84 if g.layout == "row" else 45) + i % 16 * (
            1.6 if g.layout == "row" else 4
        )
    elif method != "direct":
        raise ValueError("method")
    if method != "direct":
        angle = s.uniform(-0.55, 0.55)
    count = (
        n
        if g.tone == "warm"
        else 0
        if g.tone == "cool"
        else n - n // 3
        if g.tone == "mostly warm"
        else n // 3
        if g.tone == "mostly cool"
        else n // 2
    )
    if method == "free":
        count = s.randint(0, n)
    warm = set(s.sample(range(n), count))
    parts = []
    for j in range(n):
        a = angle + tau * j / n
        x, y = (
            (r * cos(a), r * sin(a))
            if g.layout == "ring"
            else (r * (2 * j / (n - 1) - 1), 0)
        )
        u = rng(seed, "part", i, j)
        jitter = (
            0
            if method in ("direct", "grid", "local")
            else sin(a * 2) * 2
            if method == "coherent"
            else u.uniform(-1, 1)
        )
        parts.append(
            Part(128 + x + dx, 128 + y + dy + jitter, j in warm, u.uniform(0, tau))
        )
    return tuple(parts)


def features(parts):
    xy = [(p.x, p.y) for p in parts]
    return (
        len(parts),
        sum(p.warm for p in parts),
        ("row" if max(p.y for p in parts) - min(p.y for p in parts) < 10 else "ring"),
        max(dist(p, (128, 128)) for p in xy),
    )


def valid(g, parts):
    n, w, l, _ = features(parts)
    return (
        n == g.count
        and l == g.layout
        and (g.tone != "warm" or w == n)
        and (g.tone != "cool" or w == 0)
        and all(
            16 <= p.x <= 240
            and 16 <= p.y <= 240
            and all(dist((p.x, p.y), (a.x, a.y)) >= 32 for a in parts[:i])
            for i, p in enumerate(parts)
        )
    )


def grade(g, f):
    n, w, l, r = f
    if not n:
        return 0
    colour = (
        w / n
        if g.tone == "mostly warm"
        else 1 - w / n
        if g.tone == "mostly cool"
        else 1
    )
    dev = abs(r - span(g)) if g.span != "any" else 0
    value = (
        Concept("approximately", "extent error", "px", "square", 40)
        .evaluate(Reading(dev, 0, "px", "square", "measurement"))[0]
        .value
    )
    return prod([colour, value])


def paint(g, parts):
    m = paper(INK)
    if g.kind == "nodes":
        for a, b in zip(parts, parts[1:]):
            m.append(mark("line", [a.x, a.y, b.x, b.y], GOLD, GOLD, 2))
    for p in parts:
        x, y = p.x, p.y
        if g.kind == "flowers":
            for j in range(5):
                a = p.phase + tau * j / 5
                m.append(disk(x + 10.5 * cos(a), y + 10.5 * sin(a), 4.5, WHITE))
        elif g.kind == "tiles":
            m.append(mark("rect", [x - 9, y - 9, 18, 18], WHITE))
        else:
            m.append(disk(x, y, 15 if g.kind == "suns" else 9, WHITE))
        m.append(disk(x, y, 5, RED if p.warm else BLUE))
    return svg(m)


def observe(rgb):
    # No goal, planned count or drawing parameters.
    a = rgb.astype(np.int16)
    r, g, b = a.transpose(2, 0, 1)
    red = (r - g > 105) & (r - b > 75)
    blue = (b - r > 110) & (b - g > 85)
    _, _, stats, centres = cv.connectedComponentsWithStats(
        (red | blue).astype(np.uint8)
    )
    result = []
    for (x, y), (_, _, _, _, area) in zip(centres[1:], stats[1:]):
        if not 48 <= area <= 102:
            continue
        u, v = round(x), round(y)
        patch = rgb[max(0, v - 15) : v + 16, max(0, u - 15) : u + 16]
        white = int((np.min(patch, axis=2) > 185).sum())
        kind = (
            "nodes"
            if 125 <= white < 200
            else "tiles"
            if 200 <= white < 267
            else "flowers"
            if 267 <= white < 375
            else "suns"
            if 540 <= white <= 680
            else None
        )
        result.append((Part(float(x + 0.5), float(y + 0.5), bool(red[v, u]), 0), kind))
    return result


def accepts(g, obs):
    if len(obs) != g.count or any(k != g.kind for p, k in obs):
        return False
    ps = [p for p, k in obs]
    n, w, l, r = features(ps)
    return (
        valid(g, ps)
        and (g.tone != "mostly warm" or 3 * w >= 2 * n)
        and (g.tone != "mostly cool" or 3 * w <= n)
        and (g.span == "any" or abs(r - span(g)) <= 10)
    )
