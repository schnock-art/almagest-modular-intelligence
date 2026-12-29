# SPDX-License-Identifier: MPL-2.0
"""Repeated warm paired comparison and scaling probes, separate from task evidence."""

import json, tracemalloc
from time import perf_counter_ns as clock
from random import Random
from statistics import median
import numpy as np
from language import parse
from ling_parse import candidates, interpret
from ling_graph import compile_goal, execute, build
from ling_world import cases, scenes, answer
from a43_cost import Package, measure


def expanded(text):
    p = candidates(text)
    return compile_goal(p["options"][0])


def profile():
    try:
        pack = Package()
    except (OSError, AttributeError):
        pack = None
    simple = ["count red objects", "count blue objects"]

    def service():
        totals = [0, 0, 0]
        for s, text, gold, essential in stable:
            result = interpret(candidates(text), s)
            totals[0] += 1
            totals[1] += result["spec"] == gold and not essential
            totals[2] += (
                result["decision"] == "answer"
                and result["spec"] == gold
                and result["value"] == answer(gold, s)
            )
        return totals

    methods = {"old": parse, "new": expanded}
    cold = {}
    for name, f in methods.items():
        start = clock()
        f(simple[0])
        cold[name] = clock() - start
    stable = [
        (scenes(300 + i)[0], t, g, k == "essential")
        for i in range(10)
        for _, k, t, g in cases("stable", i)
    ]
    paired = []
    for i in range(12):
        row = {}
        for key in Random(44700 + i).sample(list(methods), 2):
            f = methods[key]

            def batch():
                for j in range(32768):
                    f(simple[j % 2])

            row[key] = measure(pack, batch)[1]
        paired.append(row)
    times = np.array(
        [
            [r[key][1] for key in ("new", "old")]
            for r in paired
            if min(r["new"][1], r["old"][1]) > 0
        ]
    )
    ratio = None
    if len(times):
        draws = np.random.default_rng(44017).integers(
            0, len(times), (10000, len(times))
        )
        a, b = np.median(times[draws], axis=1).T
        ratio = [
            median(times[:, 0]) / median(times[:, 1]),
            *np.quantile(a / b, [0.025, 0.975]).tolist(),
        ]
    windows = [measure(pack, service) for _ in range(6)]
    s = stable[0][0]
    text = "count red objects left of it"
    p = candidates(text)
    g = compile_goal(p["options"][0])
    jobs = dict(
        parse=lambda: candidates(text),
        graph=lambda: compile_goal(p["options"][0]),
        execute=lambda: execute(g, s),
        binding_graph_execution=lambda: interpret(p, s),
        old=lambda: parse(simple[0]),
        new=lambda: expanded(simple[0]),
    )
    for scale in (1, 4, 12):
        jobs[f"entities{scale * len(s['objects'])}"] = lambda k=scale: execute(
            g, dict(s, objects=s["objects"] * k)
        )
        jobs[f"tokens{scale}"] = lambda k=scale: candidates("please " * k + simple[0])
        jobs[f"depth{scale}"] = lambda k=scale: build(
            [("scene", [], []), ("exist", [0], [])]
            + [("not", [j + 1], []) for j in range(k)]
        )
        jobs[f"candidates{scale * 2}"] = lambda k=scale: interpret(
            dict(p, options=p["options"] * k), s
        )
    stages = {}
    for key, fn in jobs.items():
        start = clock()
        for _ in range(1024):
            fn()
        elapsed = clock() - start
        tracemalloc.start()
        obj = fn()
        _, peak = tracemalloc.get_traced_memory()
        blocks = sum(
            x.count for x in tracemalloc.take_snapshot().statistics("filename")
        )
        tracemalloc.stop()
        stages[key] = [elapsed / 1024, peak, blocks, len(json.dumps(obj))]
    return dict(cold=cold, paired=paired, F11=ratio, stable=windows, stages=stages)


if __name__ == "__main__":
    print(json.dumps(profile(), indent=2))
