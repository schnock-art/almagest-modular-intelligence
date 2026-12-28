"""Synthetic trajectories. No policy can advance a laboratory stream."""

import math, random
from functools import lru_cache
from xml.etree import ElementTree as ET
from i_studio import svg, raster, mark, polygon, cv, np, INK, WHITE, RED, BLUE
from m314_store import digest, encode

VERSION = "ami.stream.v1"


def stream(seed, role):
    return random.Random(int(digest(encode([VERSION, seed, role])), 16))


REGIMES = [
    "stable",
    "abrupt",
    "drift",
    "recurring",
    "volatile",
    "biased",
    "delivery",
    "intermittent",
]
DOMAINS = ["art", "measure"]


def flower(action):
    # Asymmetric compensation on the right half, fixed warm focal points.
    sign = action & 1
    dx = 9 * (action // 2)
    s = [mark("rect", [0, 0, 256, 256], INK)]
    for j in range(8):
        t = j * math.pi / 4 + math.pi / 8

        def point(r, a):
            x = 128 + r * math.cos(a)
            return [x - (dx if x > 128 else 0), 128 + r * math.sin(a)]

        x, y = point(86, t)
        for i in range(2):
            s.append(
                mark(
                    "polygon",
                    sum(
                        [
                            point(r, t + a)
                            for r, a in [
                                (21, 0),
                                (62, 0.24 - 0.08 * i),
                                (116 - 12 * i, 0),
                                (62, -0.24 + 0.08 * i),
                            ]
                        ],
                        [],
                    ),
                    INK if i else WHITE,
                    INK,
                    1,
                )
            )
        s.append(mark("circle", [x, y, 10 if dx else 7], BLUE if sign else RED))
        s.append(mark("polygon", polygon(*point(49, t), 4, 5, t), WHITE))
    return svg(s)


def display(b, mode):
    img = raster(b)
    if mode & 1:
        img = img[:, :, ::-1]
    if mode >= 2:
        out = img.copy()
        out[:, 128:137] = [25, 45, 80]
        out[:, 137:] = img[:, 128:247]
        img = cv.resize(
            cv.resize(out, (80, 80), interpolation=cv.INTER_AREA), (256, 256)
        )
    return img


def visual_check(b, mode):
    img = display(b, mode)
    warm = (img[:, :, 0].astype(float) - img[:, :, 2] > 85).astype(np.uint8)
    contours = cv.findContours(warm, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
    centres = []
    for c in contours:
        m = cv.moments(c)
        if m["m00"] >= 90:
            centres.append((m["m10"] / m["m00"] + 0.5, m["m01"] / m["m00"] + 0.5))
    pts = [
        (
            128 + 86 * math.cos(i * math.tau / 8 + math.pi / 8),
            128 + 86 * math.sin(i * math.tau / 8 + math.pi / 8),
        )
        for i in range(8)
    ]
    return (
        len(ET.fromstring(b)) == 33
        and len(centres) == 8
        and all(min(math.dist(p, q) for q in centres) < 2 for p in pts)
    )


@lru_cache(maxsize=16)
def table(a, m):
    return visual_check(flower(a), m)


def patch(m):
    b = svg(
        [
            mark("rect", [0, 0, 256, 256], INK),
            mark("circle", [64, 128, 15], RED),
            mark("circle", [190, 128, 9], WHITE),
        ]
    )
    a = display(b, m)
    return int(a[128, 64, 2] > a[128, 64, 0]) + 2 * int(
        np.where(a.min(axis=2) > 220)[1].mean() > 194
    )


def transform(z, x):
    return min(120, round((1 + 0.12 * z) * x + 4 * z, 1))


def references(dom, h, rng, bias, bad):
    # One cluster, including all three repeats. Missing and outlier masks are exogenous.
    readings = []
    for _ in range(3):
        if rng.random() < 0.10:
            continue
        outlier = rng.random() < 0.06
        if dom == "art":
            m = (round(h) + bias + int(outlier)) % 4
            readings.append(patch_cached(m))
        else:
            readings.append(
                [
                    round(
                        transform(h, x)
                        + bias * 4
                        + rng.gauss(0, 0.3 + 0.009 * x)
                        + (14 if outlier else 0),
                        1,
                    )
                    for x in (0, 40, 90)
                ]
            )
    return [] if bad else readings


patch_cached = lru_cache(maxsize=4)(patch)


def trajectory(dom, regime, seed, length):
    env, noise, shocks, tasks = [
        stream(seed, k) for k in ("process", "reference", "delivery", "task")
    ]
    h = 0
    jump = env.randrange(length // 5, length // 2)
    period = env.randint(35, 78)
    phase = env.randrange(period)
    bias = 0
    result = []
    for i in range(length):
        if regime == "abrupt":
            h = 3 if i >= jump else 0
        if regime == "recurring":
            h = 3 * (((i + phase) // period) % 2)
        if regime == "drift":
            h = 1.5 * (1 - math.cos((i + phase) * math.pi / period))
        if regime == "volatile" and env.random() < (0.015 if i < length // 2 else 0.2):
            h = (h + env.randint(1, 3)) % 4
        if regime == "intermittent" and env.random() < 0.04:
            h = (h + 1) % 4
        if dom == "art":
            h = round(h)
        if i % 16 == 0:
            bias = int(noise.random() < (0.55 if regime == "biased" else 0.055))
        # Delivery-only regime uses a perfectly stable diagnostic channel.
        ref = references(dom, h, noise, bias, noise.random() < 0.03)
        shock = shocks.random() < (0.23 if regime == "delivery" else 0.025)
        end = (h + 1) % 4 if shock else h
        kind = ("absolute", "relative", "threshold")[tasks.randrange(3)]
        x = tasks.uniform(12, 65)
        y = x + tasks.uniform(8, 42)
        raw = [transform(end, u) for u in (x, y)]
        result.append(
            dict(
                h=h,
                end=end,
                shock=shock,
                bias=bias,
                ref=ref,
                task=["warm"] if dom == "art" else [kind, *raw],
                truth=[x, y],
            )
        )
    return result


def score(dom, t, a):
    if dom == "art":
        return table(int(round(a)), int(t["end"]))
    kind, u, v = t["task"]
    x, y = t["truth"]
    value = (u - 4 * a) / (1 + 0.12 * a)
    if kind == "threshold":
        return (value >= 42) == (x >= 42)
    if kind == "absolute":
        return abs(value - x) <= 2
    return abs((v - u) / (1 + 0.12 * a) - (y - x)) <= 1.5
