"""Exploratory scope and ranking counterexamples. No authentication or installation."""

from enum import Enum
from dataclasses import dataclass
from itertools import combinations
from statistics import mean
import json, math
from f12_core import Grade, Reading, Concept, aggregate, rng, allow
from f12_trial import records


class Kind(Enum):
    probability = "event frequency"
    confidence = "interpretation confidence"
    preference = "preference"
    utility = "utility"
    similarity = "similarity"
    novelty = "novelty"


@dataclass(frozen=True)
class Scalar:
    kind: Kind
    value: float

    def __post_init__(self):
        if (
            type(self.kind) != Kind
            or type(self.value) not in (float, int)
            or not math.isfinite(self.value)
            or (self.kind != Kind.utility and not 0 <= self.value <= 1)
        ):
            raise ValueError("quantity")


def decision(valid, interval):
    if type(valid) != bool:
        raise TypeError("hard requirement")
    if not valid:
        return "veto"
    if interval is None:
        return "missing"
    lo, hi = interval
    if not all(type(g) == Grade for g in interval) or lo.value > hi.value:
        raise ValueError("interval")
    if allow(valid, lo):
        return "pass"
    return "ambiguous" if allow(valid, hi) else "fail"


def network(seed):
    # Same edge count can serve very different numbers of origin-destination pairs.
    s = rng(seed, "graph")
    n = s.randint(6, 12)
    edges = list(combinations(range(n), 2))
    c = Concept(
        "dense",
        "fraction of possible edges",
        "ratio",
        "simple graph",
        1,
        increasing=True,
    )
    scores = []
    outcomes = []
    for _ in range(32):
        chosen = s.sample(edges, s.randint(1, n))
        rows = [{i} for i in range(n)]
        for a, b in chosen:
            rows[a].add(b)
            rows[b].add(a)
        scores.append(
            c.evaluate(
                Reading(
                    len(chosen) / len(edges), 0, "ratio", "simple graph", "constructed"
                )
            )[0].value
        )
        outcomes.append(
            sum(b in rows[a] or bool(rows[a] & rows[b]) for a, b in edges) / len(edges)
        )
    return [
        outcomes[0],
        outcomes[max(range(32), key=lambda i: scores[i])],
        max(outcomes),
    ]


def probe(n):
    _, rows = records(n)
    front = []
    flips = []
    for r in rows:
        from f12_core import pool, grades, ART, valid

        ps = list(pool(r["seed"], "random"))
        gs = {i: grades(p, ART) for i, p in enumerate(ps) if valid(r["n"], p)}

        def dominates(x, y):
            d = [a.value - b.value for a, b in zip(x, y)]
            return min(d) >= 0 and max(d) > 0

        front.append(
            sum(not any(dominates(x, y) for x in gs.values()) for y in gs.values())
        )

        def winner(e):
            return max(
                gs,
                key=lambda i: (
                    aggregate(grades(ps[i], (0.5 + e, *ART[1:])), "product").value
                ),
            )

        flips.append(winner(0.01) != winner(0))
    return dict(
        graph=[mean(v) for v in zip(*(network(2700000 + i) for i in range(48)))],
        pareto=mean(front),
        flips=sum(flips),
    )


if __name__ == "__main__":
    import sys

    print(json.dumps(probe(int(sys.argv[1]))))
