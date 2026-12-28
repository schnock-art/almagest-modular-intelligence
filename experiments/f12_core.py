"""Finite, local experiment. Stream roles extend ami.stream.v1."""

from dataclasses import dataclass
from math import prod, exp, isfinite, hypot, sin, cos, tau
from statistics import median
from functools import lru_cache
from b31_world import stream
from i_studio import mark, svg, raster, INK, GOLD, RED, BLUE, WHITE, cv, np
from o1_art import observe


@dataclass(frozen=True)
class Grade:
    value: float

    def __post_init__(self):
        if type(self.value) not in (int, float) or not 0 <= self.value <= 1:
            raise ValueError("degree")


@dataclass(frozen=True)
class Reading:
    value: float | None
    error: float
    unit: str
    frame: str
    source: str

    def __post_init__(self):
        if not self.source or any(
            type(v) not in (float, int) or not isfinite(v) or v < 0
            for v in ([self.error] if self.value is None else [self.error, self.value])
        ):
            raise ValueError("measurement")


@dataclass(frozen=True)
class Concept:
    name: str
    property: str
    unit: str
    frame: str
    scale: float | None
    curve: str = "linear"
    increasing: bool = False

    def __post_init__(self):
        if (
            not self.property
            or not self.name
            or self.curve not in ("linear", "gaussian")
            or type(self.increasing) != bool
            or (
                self.scale is not None
                and (
                    type(self.scale) not in (float, int)
                    or not isfinite(self.scale)
                    or self.scale <= 0
                )
            )
        ):
            raise ValueError("definition")

    def evaluate(self, r):
        if type(r) != Reading or (self.unit, self.frame) != (r.unit, r.frame):
            raise ValueError("scope")
        if r.value is None or self.scale is None:
            return None

        def at(v):
            t = max(0, v) / self.scale
            g = max(0, 1 - t) if self.curve == "linear" else exp(-2 * t * t)
            return Grade(1 - g if self.increasing else g)

        return tuple(
            sorted(
                (at(r.value - r.error), at(r.value + r.error)), key=lambda a: a.value
            )
        )


def degree(g):
    if type(g) != Grade:
        raise TypeError("explicit membership required")
    return g.value


def modify(g, word):
    v = degree(g)
    return Grade(
        {
            "very": v * v,
            "extremely": v**4,
            "somewhat": v**0.5,
            "slightly": max(0, 1 - abs(4 * v - 1)),
            "almost": max(0, 1 - abs(5 * v - 4)),
            "mostly": max(0, 2 * v - 1),
            "approximately": v**0.5,
            "more": min(1, v + 0.1),
            "less": max(0, v - 0.1),
        }[word]
    )


def aggregate(gs, method):
    if not 1 <= len(gs) <= 64:
        raise ValueError("arity")
    if None in gs:
        return None
    a = [degree(g) for g in gs]
    n = len(a)
    if method == "product":
        v = prod(a)
    elif method == "min":
        v = min(a)
    elif method == "mean":
        v = sum(a) / n
    elif method == "weighted":
        v = (sum(a) + a[0]) / (n + 1)
    elif method == "max":
        v = max(a)
    elif method == "sum":
        v = 1 - prod(1 - x for x in a)
    elif method == "luk":
        v = max(0, sum(a) - (n - 1))
    elif method == "or":
        v = float(max(a) >= 0.5)
    elif method == "crisp":
        v = float(min(a) >= 0.5)
    else:
        raise ValueError("operator")
    return Grade(min(v, 1))


def allow(valid, g):
    if type(valid) != bool:
        raise TypeError("validity")
    return valid and g is not None and degree(g) >= 0.5


def rng(seed, *path):
    if (
        type(seed) != int
        or not 0 <= seed < 2**63
        or not 1 <= len(path) <= 16
        or any(type(x) not in (int, str) for x in path)
    ):
        raise ValueError("stream")
    return stream(seed, ["f12.v1", *path])


def edit(seed, addressed, extra):
    seq = rng(seed, "seq")
    out = {}
    for i in range(8):
        for j in range(2 + int(extra and i == 0)):
            s = rng(seed, "tree", i, j) if addressed else seq
            out[f"{i}.{j}"] = [
                s.uniform(-1, 1),
                s.gauss(0, 0.2),
                s.choices([1, 2, 3], [2, 5, 1])[0],
            ]
    return out


def radical(i, b):
    x = 0
    f = 1
    while i:
        i, r = divmod(i, b)
        f /= b
        x += r * f
    return x


METHODS = "sweep grid halton random walk local aware".split()
OPS = "crisp min product weighted mean luk max sum or".split()


def pool(seed, method):
    if method not in METHODS:
        raise ValueError("method")
    s = rng(seed, "proposal")
    prev = [0.5] * 4
    for i in range(64):
        u = [s.random() for _ in range(4)]
        if method == "sweep":
            u = [(i + 0.5) / 64] * 4
        if method == "grid":
            u = [((i // b) % 4 + 0.5) / 4 for b in (1, 4, 16)] + [
                ((i + i // 4 + i // 16) % 4 + 0.5) / 4
            ]
        if method == "halton":
            u = [radical(i + 1, b) for b in (2, 3, 5, 7)]
        if method == "walk":
            u = [1 - abs(1 - ((v + s.gauss(0, 0.16)) % 2)) for v in prev]
        if method == "local":
            u = [max(0, min(1, s.gauss(0.5, 0.13))) for _ in u]
        if method == "aware":
            u = [0.34 + 0.32 * u[0], 0.34 + 0.32 * u[1], 0.25 + 0.55 * u[2], u[3]]
        prev = u
        yield tuple(u)


def points(n, p):
    a, b, c, d = p
    return [
        (
            128 + 120 * (a - 0.5) + (28 + 66 * c) * cos(tau * (i / n + d * 0.18)),
            128 + 120 * (b - 0.5) + (28 + 66 * c) * sin(tau * (i / n + d * 0.18)),
        )
        for i in range(n)
    ]


def valid(n, p):
    return all(14 <= v <= 242 for pt in points(n, p) for v in pt)


def structure(n, p):
    return tuple(3 + int(4 * ((p[3] + i * p[2] / n) % 1)) for i in range(n))


def draw(n, p):
    scene = [mark("rect", [0, 0, 256, 256], INK)]
    for (x, y), k in zip(points(n, p), structure(n, p)):
        for j in range(k):
            a = tau * j / k
            scene.append(
                mark(
                    "circle",
                    [x + 9 * cos(a), y + 9 * sin(a), 4],
                    GOLD if j % 3 else BLUE,
                )
            )
        scene.append(mark("circle", [x, y, 5], RED))
    return svg(scene)


def inspect(rgb, n):
    obs = observe(rgb)
    if len(obs) != n:
        return False, None
    x, y = np.mean([o[:2] for o in obs], axis=0)
    radius = np.mean([hypot(u - x, v - y) for u, v, *_ in obs])
    return bool(hypot(x - 128, y - 128) <= 25 and 55 <= radius <= 78), [
        float(x),
        float(y),
        float(radius),
    ]


@lru_cache(maxsize=64)
def concept(label, scale):
    return Concept(label, "absolute deviation", "fraction", "brief", scale)


def grades(p, target):
    return [
        concept(str(i), s).evaluate(
            Reading(abs(x - y), 0, "fraction", "brief", "plan")
        )[0]
        for i, (x, y, s) in enumerate(
            zip(p, target, (0.45, 0.45, 0.55, 0.75), strict=True)
        )
    ]


ART = (0.5, 0.5, 0.58, 0.45)


def choose(scores, method):
    return max(scores, key=lambda i: degree(aggregate(scores[i], method)), default=None)
