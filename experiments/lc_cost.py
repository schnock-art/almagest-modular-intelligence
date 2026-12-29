# SPDX-License-Identifier: MPL-2.0
"""Repeated regression windows. No response wait in clocks."""

import json, tracemalloc
from random import Random
from time import perf_counter_ns as clock
from copy import deepcopy
from lc_world import world, episode, graded
from lc_questions import plan, options, profile, revise
from lc_language import interpret, decide
from lc_extra import shortcut
from a43_cost import Package, measure


def cost():
    jobs = [world(630000 + j, i, "balanced") for j in range(8) for i in range(14)]

    def request(job, m):
        w, a, y = job
        view = deepcopy(w)
        p = shortcut(view) if m == "shortcut" else plan(view, m, 0)
        return episode(view, a, y, p)[0]

    def batch(m):
        return sum(request(j, m) for _ in range(24) for j in jobs)

    modes = ["direct", "error", "shortcut"]
    try:
        pack = Package()
    except (OSError, AttributeError):
        pack = None
    windows = []
    for i in range(5):
        row = {}
        for m in Random(i).sample(modes, 3):
            if i == 0:
                batch(m)
            hits, prices = measure(pack, lambda: batch(m))
            row[m] = [len(jobs) * 24, hits, *prices]
        windows.append(row)
    w = jobs[0][0]
    pts, refs, op, _ = next(graded(630000))
    ids, _, q = plan(w, "error", 0)
    stages = dict(
        candidate=lambda: interpret("Can you draw a circle?"),
        graph=lambda: deepcopy(w),
        retrieve=lambda: profile(w),
        grade=lambda: decide(pts, refs, op, "linear"),
        counterfactual=lambda: options(w, ids, 0.05),
        reply_lookup=lambda: next(v for v in w["questions"] if v["name"] == q)[
            "values"
        ][0],
        revision=lambda: revise(w, ids, q, ("answer", 0)),
    )
    for m in modes:
        stages[m] = lambda m=m: request(jobs[0], m)
    measurements = {}
    for key, fun in stages.items():
        t = clock()
        for _ in range(2048):
            fun()
        elapsed = (clock() - t) / 2048
        tracemalloc.start()
        _ = fun()
        measurements[key] = [elapsed, *tracemalloc.get_traced_memory()]
        tracemalloc.stop()
    return dict(windows=windows, measurements=measurements)


if __name__ == "__main__":
    print(json.dumps(cost(), indent=2))
