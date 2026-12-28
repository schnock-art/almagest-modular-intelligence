"""Bounded physical-file controls and deterministic synthetic environment.
Only the probe response crosses the active observation boundary.
"""

import math
import random
from xml.etree import ElementTree as ET

from i_studio import INK, RED, WHITE, cv, mark, np, polygon, raster, svg
from i_study import send
from m314_store import digest, encode


def task(domain, kind, seed):
    rng = random.Random(seed)
    info = dict(
        schema="ami.env.v1",
        domain=domain,
        kind=kind,
        unit="px" if domain == "art" else rng.choice(["mm", "ms", "g"]),
    )
    if domain == "art":
        info.update(order=rng.randint(5, 10), tolerance=14 if kind == "relative" else 1)
    else:
        info.update(
            raw=[rng.randrange(28, 90, 2), rng.randrange(94, 156, 2)], tolerance=0.01
        )
    return info


def render(t, a):
    n = t["order"]
    dx, colour = a
    s = [mark("rect", [0, 0, 256, 256], INK)]
    for j in range(n):
        u = j * math.tau / n - math.pi / 2

        def at(r, v):
            return [128 + dx + r * math.cos(v), 128 + r * math.sin(v)]

        for layer in (0, 1):
            pts = sum(
                [
                    at(r, u + v * math.pi / n)
                    for r, v in [(18, 0), (56, -0.84), (112, 0), (56, 0.84)]
                ]
                if layer == 0
                else [
                    at(r, u + v * math.pi / n)
                    for r, v in [(29, 0), (56, -0.54), (99, 0), (56, 0.54)]
                ],
                [],
            )
            s.append(mark("polygon", pts, INK if layer else WHITE, INK, 1))
        s.append(mark("circle", [*at(74, u), 9], colour))
        s.append(mark("polygon", polygon(*at(39, u), 5, 4, u), WHITE))
    s.append(mark("circle", [128 + dx, 128, 19], colour, WHITE, 2))
    return svg(s)


def transform(b, state):
    x, flip = state
    rgb = raster(b)
    if flip:
        rgb = rgb[:, :, ::-1]
    if flip == 2:
        rgb = cv.resize(
            cv.resize(rgb, (64, 64), interpolation=cv.INTER_AREA), (256, 256)
        )
    return np.roll(rgb, x, axis=1)


def instrument(x, state):
    bias, scale = state
    return bias + (1 + scale) * x


def probe(t, state, test):
    if test == "blank":
        return 0
    if t["domain"] == "art":
        if test == "zero":
            b = svg(
                [
                    mark("rect", [0, 0, 256, 256], INK),
                    mark("rect", [110, 110, 36, 36], WHITE),
                ]
            )
            rgb = transform(b, state)
            return round(float(np.where(rgb.min(axis=2) > 220)[1].mean()) - 127.5)
        rgb = transform(svg([mark("rect", [0, 0, 256, 256], RED)]), state)
        return int(rgb[128, 128, 2] > rgb[128, 128, 0])
    if test == "zero":
        return instrument(0, state)
    # Reference separation cancels offsets. Scale to requested precision.
    d = 10 if t["unit"] == "ms" else 5
    return (instrument(d, state) - instrument(0, state)) / d - 1


def verify(t, blob, state):
    x, y = state
    if t["domain"] == "art":
        tree = ET.fromstring(blob)
        rgb = transform(blob, state)
        dots = [e for e in tree if e.tag.endswith("}circle")]
        n = t["order"]
        structure = len(dots) == n + 1 and len(tree) == 4 * n + 2
        warm = (rgb[:, :, 0].astype(float) - rgb[:, :, 2] > 90).astype(np.uint8)
        contours = cv.findContours(warm, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
        centres = []
        for c in contours:
            m = cv.moments(c)
            if m["m00"] >= 120:
                centres.append((m["m10"] / m["m00"] + 0.5, m["m01"] / m["m00"] + 0.5))
        expected = [(128, 128)] + [
            (
                128 + 74 * math.sin(j * math.tau / n),
                128 - 74 * math.cos(j * math.tau / n),
            )
            for j in range(n)
        ]
        ok = (
            structure
            and len(centres) == n + 1
            and all(
                min(math.dist(a, b) for b in centres) <= t["tolerance"]
                for a in expected
            )
        )
        return dict(ok=bool(ok), visible=len(centres), structure=structure)
    import json

    r = json.loads(blob)
    a, b = t["raw"]
    value = ((b - a) if t["kind"] == "relative" else (a - x)) / (1 + y)
    return dict(
        ok=r["unit"] == t["unit"] and abs(r["value"] - value) <= t["tolerance"],
        error=abs(r["value"] - value),
    )


def execute(t, a, state, persist):
    if a is None:
        return dict(ok=False, accepted=False)
    b = render(t, a) if t["domain"] == "art" else encode(dict(unit=t["unit"], value=a))
    file = None
    if persist:
        if t["domain"] == "art":
            file, b = send(t, b)
        else:
            import uuid

            from o1_ports import permit, publish

            file = "ref-" + uuid.uuid4().hex + ".json"
            b = publish(permit(file, digest(encode(t))), b, lambda: digest(encode(t)))
    return dict(verify(t, b, state), file=file, sha=digest(b), accepted=True)
