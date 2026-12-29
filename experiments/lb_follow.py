# SPDX-License-Identifier: MPL-2.0
"""Registered intact-label challenge and representation-neutral comparison."""

from collections import Counter
from random import Random
import json
import numpy as np
from lb_identity import trials, track
from lb_conserve import inspect, STAGES, trial
from ling_bind import guarded
from ling_graph import execute


def correspondence(cases):
    c = Counter()
    for case in cases:
        a, b, j = case["before"], case["after"], case["expected"]
        ids = [i for i, x in enumerate(b) if tuple(x[1:3]) == tuple(a[1:3])]
        if j is None:
            c["absent_or_unknown"] += 1
            c["description_commit"] += len(ids) == 1
            continue
        c["description_correct"] += ids == [j]
        c["description_wrong"] += len(ids) == 1 and ids != [j]
        c["description_unresolved"] += len(ids) != 1
        matches = track(a, b, "continuity")
        c["unique"] += len(matches) == 1
        c["correct"] += matches == [j]
        c["strict_correct"] += len(matches) == 1 and matches == [j]
        ambiguous = [list(x) for x in b]
        ambiguous[(j + 1) % len(b)][3] = a[3]
        c["shared_unresolved"] += len(track(a, ambiguous, "continuity")) != 1
        for x in ambiguous:
            x[-1] = "unknown"
        c["lost_unresolved"] += not track(a, ambiguous, "continuity")
    return c


def verify_members(scene, receipt):
    if scene.get("complete") is not True or len(scene["kinds"]) != len(
        scene["objects"]
    ):
        return False
    return sorted(receipt) == [
        i for i, label in enumerate(scene["kinds"]) if label == "valves"
    ]


def probe(n):
    r = Random(f"lb-receipt/{n}")
    kinds = ["flowers", "valves"] + [
        r.choice(["valves", "flowers", "stones"]) for _ in range(6)
    ]
    r.shuffle(kinds)
    objects = [(r.choice(["red", "blue"]), i, i) for i in range(len(kinds))]
    plan = trial(n, True)[0]["expected"]
    plan["category"] = "valves"
    c = Counter()
    for revision in (False, True):
        if revision:
            objects.append(("red", len(objects), 0))
            kinds.append("flowers")
        s = dict(kinds=kinds, objects=objects, source="inventory", complete=True)
        request = guarded("count red valves", s)
        graph = request["graph"]
        expected = sum(k == "valves" and x[0] == "red" for k, x in zip(kinds, objects))
        assert request["value"] == expected
        for valid, receipt in [
            (False, list(range(len(objects)))),
            (True, list(reversed(request["parsed"]["membership"]))),
        ]:
            projected = dict(objects=[objects[i] for i in receipt])
            value = execute(graph, projected)
            label = inspect("ledger", plan, [plan.copy() for _ in STAGES], [])[0]
            checks = dict(
                label=label,
                answer=value == expected,
                receipt=verify_members(s, receipt),
            )
            for key, accept in checks.items():
                c[key + ("_false" if valid else "_bad")] += accept != valid
            if not valid and not revision:
                c["coincident"] += value == expected
    return c


def follow():
    result = Counter()
    dif = []
    old = Counter()
    for i in range(128):
        old.update(correspondence(trials(550000 + i)))
        result.update(correspondence(trials(560000 + i)))
        c = probe(560000 + i)
        result.update(c)
        dif.append((c["label_bad"] - c["receipt_bad"]) / 2)
    boot = np.random.default_rng(45122).choice(dif, (10000, 128)).mean(1)
    return dict(
        original=old,
        fresh=result,
        contrast=[float(np.mean(dif)), *np.quantile(boot, [0.025, 0.975]).tolist()],
    )


if __name__ == "__main__":
    print(json.dumps(follow(), indent=2))
