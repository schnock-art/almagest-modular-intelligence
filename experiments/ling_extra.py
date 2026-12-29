# SPDX-License-Identifier: MPL-2.0
"""Paired visibility intervention. Gold identities never reach translation."""

from random import Random
from collections import Counter
from ling_parse import candidates, interpret
import numpy as np, json


def supplement():
    total = Counter()
    deltas = []
    for seed in range(440000, 440096):
        r = Random(seed)
        locations = r.sample(range(1, 10), 2)
        objects = [(r.choice(["red", "blue"]), r.randrange(11), 0) for _ in range(9)]
        labels = [r.choice(["flowers", "valves", "stones"]) for _ in objects]
        evidence = dict(source="local", objects=objects)
        delta = 0
        for d in ("left", "right"):
            p = candidates(f"Count red objects {d} of it.")
            y = [
                sum(
                    c == "red" and (x < a if d == "left" else x > a)
                    for c, x, _ in objects
                )
                for a in locations
            ]
            for visible in ((0,), (1,), (), (0, 1)):
                evidence["anchors"] = [
                    dict(visible=i in visible, x=x, id=i, time=0)
                    for i, x in enumerate(locations)
                ]
                a = interpret(p, evidence)
                if len(visible) == 1:
                    correct = visible[0]
                    assisted = (
                        a["spec"][-1] == d + str(correct) and a["value"] == y[correct]
                    )
                    guess = int(d == "right")
                    base = interpret(p, evidence, False, "raw")
                    total["first"] += (
                        base["spec"][-1] == d + str(correct)
                        and base["value"] == y[correct]
                    )
                    total["direction"] += guess == correct
                    total["bound"] += assisted
                    delta += int(assisted) - int(guess == correct)
                elif visible:
                    assert a["decision"] == "clarify"
                    total["common" if y[0] == y[1] else "different"] += 1
                    assert a["common"] == (y[0] if y[0] == y[1] else None)
                else:
                    total["no_binding_refused"] += a["decision"] == "refuse"
        deltas.append(delta / 4)
        for noun in ("valves", "flowers"):
            a = interpret(candidates("count red " + noun), evidence)
            expected = sum(
                label == noun and o[0] == "red" for label, o in zip(labels, objects)
            )
            total["mixed_wrong"] += a["value"] != expected
            total["mixed_sent"] += a["decision"] == "answer"
        total["dimension_rejected"] += (
            interpret(candidates("convert 4 min to cm"), evidence)["decision"]
            == "incompatible"
        )
        p = candidates("count red objects while preserving their anonymity")
        total["residual"] += (
            bool(p["residual"]) and interpret(p, evidence)["decision"] == "partial"
        )
    dist = np.random.default_rng(44018).choice(deltas, (10000, len(deltas))).mean(1)
    return dict(
        counts=total,
        difference=[
            float(np.mean(deltas)),
            *np.quantile(dist, [0.025, 0.975]).tolist(),
        ],
    )


if __name__ == "__main__":
    print(json.dumps(supplement(), indent=2))
