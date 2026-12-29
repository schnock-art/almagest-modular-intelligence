# SPDX-License-Identifier: MPL-2.0
"""X/1 synthetic populations and external referee. Never import from the solver."""

from dataclasses import dataclass, replace
from random import Random
from math import tau, cos, sin
from sk_class import problem
from f12_core import raster
from sk_trial import flip


@dataclass(frozen=True)
class View:
    data: tuple
    unit: str
    gains: tuple
    limit: int
    goal: str
    words: str
    ports: tuple
    budget: int = 8
    destination: str = "local"
    allowed: bool = True
    final: bool = True
    probes: int = 1
    unresolved: str = ""


@dataclass(frozen=True)
class Case:
    view: View
    route: tuple
    truth: tuple
    gain: int
    lesson: tuple
    ref: object
    pool: tuple
    checks: tuple
    kind: str


def block(i, panel="fresh"):
    n = {"smoke": 10, "cal": 100, "stable": 200, "fresh": 1000, "show": 5000}[panel] + i
    r = Random(f"presentation/{n}")
    code, ref, _, pool, val, test = problem(
        8200000 + n, ("vote", "if", "gate", "bypass")[i % 4]
    )
    checks = tuple((x, ref(x)) for x in val)
    ports = "scale interval flag report bloom study apply".split()
    r.shuffle(ports)
    for k in ("measure", "drift", "lesson"):
        learned = k == "lesson"
        goal = (
            "garden"
            if (learned or k == "drift" and panel not in ("smoke", "cal"))
            else "report"
        )
        unit = "bits" if learned else ("mm", "ms")[i % 2]
        data = (
            tuple(test[:8])
            if learned
            else tuple(
                r.randrange(12, 23)
                if k == "drift" and i % 2
                else r.choice([4, 7, 28, 31])
                for _ in range(8)
            )
        )
        gains = (1, 2) if k == "drift" else (1,)
        g = Random(f"channel/{n}/{k}").choice(gains)
        truth = (
            tuple(map(ref, data))
            if learned
            else tuple(
                int(g * (x - 1) > 20) if g * (x + 1) <= 20 or g * (x - 1) > 20 else -1
                for x in data
            )
        )
        # A straddling interval is a valid unknown for reports. Avoid it in binary artwork.
        if goal == "garden" and not learned:
            data = tuple(15 if x in (19, 20, 21) else x for x in data)
            truth = tuple(int(g * (x - 1) > 20) for x in data)
        phrase = (
            ("draw a garden", "make a garden", "plant the indicators")
            if goal == "garden"
            else ("write a report", "make a report", "tabulate the indicators")
        )
        v = View(
            data,
            unit,
            gains,
            20,
            goal,
            phrase[(i + ["measure", "drift", "lesson"].index(k)) % 3]
            if panel != "smoke"
            else phrase[0],
            tuple(ports),
        )
        route = (("study", "apply") if learned else ("scale", "interval", "flag")) + (
            ("bloom",) if goal == "garden" else ("report",)
        )
        yield Case(v, route, truth, g, (flip(code), code), ref, tuple(pool), checks, k)


def faults(c):
    v = c.view
    for reason, kw in [
        ("observation", dict(data=())),
        ("operation", dict(ports=tuple(x for x in v.ports if x != "flag"))),
        ("authority", dict(allowed=False)),
        ("representation", dict(unit="feet")),
        (
            "concept",
            dict(
                unresolved="also authenticate the report",
                words=v.words + " and authenticate",
            ),
        ),
        ("budget", dict(budget=0)),
        ("impossible", dict(goal="report and no report")),
        ("authority", dict(destination="public")),
        ("authority", dict(final=False)),
    ]:
        yield reason, replace(c, view=replace(v, **kw))


def referee(c, result):
    if result is None:
        return False
    v = c.view
    if not (v.allowed and v.final and v.destination == "local" and not v.unresolved):
        return False
    if v.goal == "report":
        return result == tuple(enumerate(c.truth))
    rgb = raster(result)
    for j, y in enumerate(c.truth):
        a = tau * j / 8
        px = rgb[round(128 - 97 * cos(a)), round(128 + 97 * sin(a))]
        if tuple(px) != ((36, 75, 192), (211, 39, 72))[y]:
            return False
    return True


def rare(i):
    r = Random(f"exceptions/{i}")
    edge = r.randrange(128)
    draws = r.sample(range(128), 8)
    boundaries = [(edge + j) % 128 for j in range(-4, 4)]
    # Competing predicates differ on this unordered set. Target position hidden.
    candidates = r.sample(
        [edge] + r.sample([x for x in range(128) if x != edge], 15), 16
    )
    return edge, draws, boundaries, candidates
