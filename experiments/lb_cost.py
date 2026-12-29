# SPDX-License-Identifier: MPL-2.0
"""Stable instrument controls. No additional language cases."""

import json, tracemalloc
from statistics import median
from random import Random
from time import perf_counter_ns as clock
from lb_cache import stream, service
from lb_dialogue import dialogue, session
from a43_cost import Package, measure
from m314_store import encode
from ling_parse import candidates
from ling_graph import compile_goal


def study():
    data = {}
    modes = ["prefix", "current", "dependencies", "selective"]
    for size in (16, 64):
        for dense in (False, True):
            for power in range(9):
                length = 2**power
                samples = {m: [] for m in modes}
                for j in range(3):
                    events, truth = stream(540000 + j, length, size, dense)
                    for m in Random(f"{size}/{power}/{j}").sample(modes, len(modes)):
                        r = service(events, truth, m)
                        assert r["correct"] == length
                        samples[m].append(
                            [r[k] for k in ("wall", "cpu", "bytes", "executions")]
                        )
                data[f"{size}/{int(dense)}/{length}"] = {
                    k: [median(col) for col in zip(*v)] for k, v in samples.items()
                }
    memory = {}
    for m in modes:
        args = stream(540002, 64)
        tracemalloc.start()
        r = service(*args, m)
        peak = tracemalloc.get_traced_memory()[1]
        live = sum(x.count for x in tracemalloc.take_snapshot().statistics("filename"))
        tracemalloc.stop()
        memory[m] = [peak, live, r["bytes"]]
    try:
        pack = Package()
    except (AttributeError, OSError):
        pack = None
    windows = []
    jobs = [stream(n, 64) for n in range(540000, 540008)]
    for j in range(4):
        row = {}
        for k in Random(j).sample(modes, len(modes)):
            repeats = 1 if k == "prefix" else 32

            def batch():
                return sum(
                    service(*args, k)["correct"]
                    for args in jobs
                    for _ in range(repeats)
                )

            hits, cost = measure(pack, batch)
            assert hits == repeats * 512
            row[k] = [hits, *cost]
        windows.append(row)
    edits = {}
    for mode in ("replay", "snapshot", "inverse", "fresh"):
        jobs = [dialogue(n) for n in range(540000, 540008)]
        start = clock()
        for _ in range(16):
            for initial, lines in jobs:
                state = session(initial, lines, mode)
        edits[mode] = [(clock() - start) / 128, len(encode(state))]
    stages = {}
    text = "count red valves"
    p = candidates(text)
    for k, f in dict(
        parse=lambda: candidates(text), compile=lambda: compile_goal(p["options"][0])
    ).items():
        t = clock()
        for _ in range(4096):
            f()
        stages[k] = (clock() - t) / 4096
    return dict(
        medians=data, windows=windows, memory=memory, edits=edits, stages=stages
    )


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
