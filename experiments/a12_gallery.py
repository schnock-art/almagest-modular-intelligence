"""Seventh exhibition. Deterministic source geometry, scored by release ports."""

import math, sys, json, subprocess
from pathlib import Path
from i_studio import svg, mark, raster, INK, RED, WHITE, BLUE
from o1_art import GOLD
from i_study import send
from a12 import BENCH, program, exchange

ROOT = Path(__file__).resolve().parents[1] / "docs/a12-gallery"
# count, nominal radius, asymmetry, petal modulation, warm count
DESIGNS = {
    "orbit": (5, 79, 0, 0.12, 5),
    "ember": (5, 58, 0.10, 0.09, 4),
    "tide": (5, 66, 0.04, 0.13, 3),
    "eclipse": (4, 52, 0, 0.12, 4),
}


def draw(spec):
    n, r, shift, jitter, warm = spec
    scene = [mark("rect", [0, 0, 256, 256], INK)]
    radii = []
    contained = True
    for j in range(n):
        theta = math.tau * j / n - math.pi / 2
        radius = r * (1 + shift * math.cos(j * math.tau / n))
        radii.append(radius)

        def xy(d, t=theta):
            return [128 + d * math.cos(t), 128 + d * math.sin(t)]

        x, y = xy(radius)
        scene.append(mark("line", [128, 128, x, y], "none", GOLD, 2))
        for side in (-1, 1):
            scene.append(
                mark(
                    "polygon",
                    xy(radius * 0.18)
                    + xy(radius * 0.38, theta + side * 0.40)
                    + xy(radius * 0.64)
                    + xy(radius * 0.41, theta + side * 0.12),
                    BLUE,
                    WHITE,
                    1,
                )
            )
        color = (RED if j % 2 == 0 else GOLD) if j < warm else BLUE
        for scale, fill, stroke in [
            (28, color, WHITE),
            (17, INK, GOLD),
            (13, color, "none"),
        ]:
            points = []
            for u in range(64):
                a = u * math.tau / 64
                z = (
                    scale
                    * (0.77 + 0.23 * math.cos(8 * a))
                    * (1 + jitter * math.sin(3 * a))
                )
                points.extend(
                    [x + z * math.cos(a + theta), y + z * math.sin(a + theta)]
                )
            contained &= all(1 <= v <= 255 for v in points)
            scene.append(mark("polygon", points, fill, stroke, 1))
        scene.extend(
            [
                mark("circle", [x, y, 6], WHITE),
                mark("circle", [x, y, 3], INK),
                mark("circle", xy(radius + 37) + [2], GOLD),
            ]
        )
        contained &= radius + 39 <= 128
    scene.extend(
        [
            mark("circle", [128, 128, 10], INK, GOLD, 2),
            mark("circle", [128, 128, 5], RED),
        ]
    )
    return (
        svg(scene),
        [
            sum(radii) / n,
            max(radii) - min(radii),
            jitter,
            warm / n,
            n * 28**2 / (max(radii) + 28) ** 2,
        ],
        contained,
    )


def assess(w, spec, features, contained):
    inputs = [
        dict(evidence=["true"] * spec[0]),
        dict(count=5),
        dict(truth=str(contained).lower()),
    ]
    curves = [
        dict(linear=[[0, 1], [150, 0]]),
        dict(linear=[[0, 1], [42, 0]]),
        dict(triangle=[0, 0.12, 0.24]),
        dict(linear=[[0, 0], [1, 1]]),
        dict(trapezoid=[0, 0.34, 0.65, 1]),
    ]
    for i, (x, c) in enumerate(zip(features, curves)):
        s = dict(frame=1, unit="pixel" if i < 2 else "count")
        inputs.extend([dict(reading=[s, x]), dict(curve=[s, c])])
    steps = [("exactly", 0, 1), ("both", 13, 2)] + [
        ("membership", 3 + 2 * j, 4 + 2 * j) for j in range(5)
    ]
    for op in ["minimum", "product", "luk_and"]:
        last = 15
        for i in range(16, 20):
            steps.append((op, last, i))
            last = len(inputs) + len(steps) - 1
    out = exchange(w, program(inputs, *steps))["Ok"]
    scores = [out[i]["grade"] for i in (10, 14, 18)]
    gate = exchange(w, program(inputs, *steps, ("eligible", 14, 23)))
    return dict(
        criteria=[x["grade"] for x in out[2:7]],
        scores=scores,
        gate=gate.get("Err", "pass"),
    )


def main(write):
    report = {}
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        for name, spec in DESIGNS.items():
            b, v, inside = draw(spec)
            file = ROOT / (name + ".svg")
            if write:
                ROOT.mkdir(exist_ok=True)
                _, actual = send(["math", name], b)
                with file.open("xb") as f:
                    f.write(actual)
            assert file.read_bytes() == b and raster(b).shape[:2] == (256, 256)
            report[name] = assess(w, spec, v, inside)
        w.stdin.close()
        assert w.wait() == 0
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    main("--publish" in sys.argv)
