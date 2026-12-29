# SPDX-License-Identifier: MPL-2.0
"""Versioned inventory tree. No permissions in stored nodes."""

from random import Random
from time import perf_counter_ns as clock, process_time_ns as cpu
from ling_bind import guarded
from ling_parse import candidates
from ling_graph import compile_goal, execute
from m314_store import encode

MODES = ("prefix", "current", "stale", "periodic", "local", "dependencies", "selective")


def stream(n, length, width=16, dense=False):
    r = Random(f"lb-inventory/{n}/{length}/{width}/{dense}")
    kinds = ["flowers", "valves", "stones"]

    def branch():
        return (
            tuple(r.choice(kinds) for _ in range(6)),
            tuple((r.choice(("red", "blue")), j, 0) for j in range(6)),
        )

    live = {}
    events = []
    truth = []
    for i in range(length):
        ids = range(width) if i == 0 or dense else [r.randrange(width)]
        patch = {j: branch() for j in ids}
        live.update(patch)
        text = ("Count red valves", "Please count red valves.", "Tally red valves")[
            r.randrange(3)
        ]
        permit = i % 13 != 8
        events.append((text, patch, permit))
        count = sum(
            k == "valves" and x[0] == "red"
            for kinds_, xs in live.values()
            for k, x in zip(kinds_, xs)
        )
        truth.append((count, count >= 10, count % 2, permit))
    return events, truth


def service(events, truth, mode, detail=False):
    start = clock()
    pc = cpu()
    values = {}
    cache = {}
    plans = {}
    correct = stale = kept = eligible = executions = denied = 0
    answers = []
    for i, (text, patch, permit) in enumerate(events):
        if mode == "prefix":
            values = {}
            plans = {}
            for line, change, _ in events[: i + 1]:
                plans[line] = compile_goal(candidates(line)["options"][0])
                values.update(change)
        else:
            if text not in plans:
                plans[text] = compile_goal(candidates(text)["options"][0])
            values.update(patch)
        width = len(values)
        affected = set()
        for k in patch:
            node = width + k
            while node:
                affected.add(node)
                node //= 2
        if i:
            eligible += width * 2 - 1 - len(affected)
        full = mode in ("prefix", "current") or (mode == "periodic" and i % 4 == 0)
        changed = set()
        for node in range(2 * width - 1, 0, -1):
            leaf = node >= width
            recompute = full or node not in cache
            if mode == "local":
                recompute |= leaf and node in affected
            if mode == "dependencies":
                recompute |= node in affected
            if mode == "selective":
                recompute |= (
                    node in affected
                    if leaf
                    else (node * 2 in changed or node * 2 + 1 in changed)
                )
            if not recompute:
                if i and node not in affected:
                    kept += 1
                continue
            executions += 1
            if leaf:
                kinds, xs = values[node - width]
                # Same complete, labelled binding as the L4A adapter. Rebind the cached plan to each branch.
                g = plans[text]
                subject = g["nodes"][0]["args"][0]
                if len(kinds) != len(xs) or not all(kinds):
                    raise ValueError("membership")
                v = execute(
                    g, dict(objects=[x for x, k in zip(xs, kinds) if k == subject])
                )
            else:
                v = cache[node * 2] + cache[node * 2 + 1]
            if cache.get(node) != v:
                changed.add(node)
            cache[node] = v
        total = cache[1]
        result = (total, total >= 10, total % 2, permit)
        if not permit:
            denied += 1
        correct += result == truth[i]
        stale += result != truth[i]
        if detail:
            answers.append(
                [i, sorted(patch), total, len(affected), len(changed), permit]
            )
    wall = clock() - start
    return dict(
        correct=correct,
        stale=stale,
        kept=kept,
        eligible=eligible,
        executions=executions,
        denied=denied,
        wall=wall,
        cpu=cpu() - pc,
        bytes=len(encode([values, cache, plans, events if mode == "prefix" else []])),
        trace=answers,
    )


def trial(n, length):
    data = stream(n, length)
    return {
        m: service(*data, m)
        for m in Random(f"order/{n}/{length}").sample(MODES, len(MODES))
    }


def check_adapter():
    events, _ = stream(510000, 2)
    for text, patch, _ in events:
        for kinds, xs in patch.values():
            s = dict(objects=xs, kinds=kinds, complete=True, source="test")
            assert guarded(text, s)["value"] == sum(
                x[0] == "red" and k == "valves" for x, k in zip(xs, kinds)
            )
