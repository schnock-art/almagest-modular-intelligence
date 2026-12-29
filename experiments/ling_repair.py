# SPDX-License-Identifier: MPL-2.0
"""Matched group-by oracle. No scoring information goes to either adapter."""

from collections import Counter
from random import Random
from itertools import product
import json
import numpy as np
from ling_bind import guarded
from ling_parse import candidates, interpret


def panel():
    totals = Counter()
    dif = []
    for seed in range(450000, 450096):
        r = Random(seed)
        pairs = [
            (r.choice(("flowers", "valves", "stones")), r.choice(("red", "blue")))
            for _ in range(r.randint(4, 20))
        ]
        counts = Counter(pairs)
        s = dict(
            source="inventory",
            complete=True,
            kinds=[k for k, _ in pairs],
            objects=[(c, i, 0) for i, (_, c) in enumerate(pairs)],
        )
        d = 0
        for noun, c in product(("flowers", "valves"), ("red", "blue")):
            for text, gold in (
                (f"count {c} {noun}", counts[noun, c]),
                (
                    f"count {noun} except {c} {noun}",
                    counts[noun, "blue" if c == "red" else "red"],
                ),
                (f"check for at least 2 {c} {noun}", counts[noun, c] >= 2),
            ):
                a = interpret(candidates(text), s)
                b = guarded(text, s)
                ok = lambda x: (
                    x["decision"] == "answer"
                    and type(x["value"]) == type(gold)
                    and x["value"] == gold
                )
                d += int(ok(b)) - int(ok(a))
                totals["prior"] += ok(a)
                totals["bound"] += ok(b)
                totals["n"] += 1
                for fault, changes in (
                    ("membership", dict(kinds=None)),
                    ("incomplete", dict(complete=False)),
                ):
                    totals[fault + "_release"] += (
                        guarded(text, dict(s, **changes))["decision"] == "answer"
                    )
        dif.append(d / 12)
    dist = np.random.default_rng(45018).choice(dif, (10000, 96)).mean(1)
    return dict(
        totals=totals,
        difference=[float(np.mean(dif)), *np.quantile(dist, [0.025, 0.975]).tolist()],
    )


if __name__ == "__main__":
    print(json.dumps(panel(), indent=2))
