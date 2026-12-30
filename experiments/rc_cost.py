# SPDX-License-Identifier: MPL-2.0
"""Physical windows on replayed inputs, separate from interaction effort."""

from random import Random
from statistics import median
from time import perf_counter_ns as clock
import tracemalloc, json
from a43_cost import Package, measure
from rc_trial import samples, matches, recover, sealed
from rc_state import history, instructions, decode, affected, GRAPH, KINDS
from rc_roles import parse, mentions, roles, unresolved, baseline


def stream(lines):
    state = dict.fromkeys(KINDS, "red")
    log = []
    for line in lines:
        state.update(decode(line))
        log.append(tuple(state[k] for k in KINDS))
    return log


def study():
    data = {}
    for dense in (False, True):
        for n in (1, 4, 16, 64):
            results = {k: [] for k in ("local", "full", "stream")}
            for j in range(8):
                lines = instructions(730000 + j, j % 3, n, dense)
                truth = stream(lines)
                for m in Random(j).sample(list(results), 3):
                    t = clock()
                    states = (
                        stream(lines) if m == "stream" else history(lines, m == "full")
                    )
                    elapsed = clock() - t
                    assert states == truth
                    results[m].append(elapsed)
            data[f"{int(dense)}/{n}"] = {k: median(v) for k, v in results.items()}
    jobs = [
        (f, y, t, "standalone" if f in ("protect", "edit") else "reply")
        for _, f, y, t, _ in samples()
    ]

    def batch(m):
        ok = wrong = 0
        for f, y, t, mode in jobs:
            if m in ("raw", "validated"):
                p = parse(t, mode, True, m == "validated")
                success = matches(f, y, p)
                v = p["target"]
            else:
                v = baseline(t, m)
                success = (v or "hold") == y
            ok += success
            wrong += v is not None and not success
        return [ok, wrong]

    try:
        pack = Package()
    except (OSError, AttributeError):
        pack = None
    modes = ["raw", "validated", "last", "frozen", "neg", "vocab"]
    for m in modes:
        batch(m)
    windows = []
    for i in range(5):
        row = {}
        for m in Random(i).sample(modes, len(modes)):

            def repeated():
                return [batch(m) for _ in range(5)]

            answers, cost = measure(pack, repeated)
            assert all(a == answers[0] for a in answers)
            row[m] = [*answers[0], *cost]
        windows.append(row)
    t = "select blue and protect red"
    ms = roles(t, mentions(t, True))
    lines = instructions(730000, 0)
    trace = history(lines, trace=True)
    script = sealed("recovery")[0]
    p = parse(t, "standalone")
    stages = dict(
        mentions=lambda: mentions(t, True),
        scope_roles=lambda: roles(t, [dict(x) for x in ms]),
        guard=lambda: unresolved(t, ms, "standalone"),
        retrieve=lambda: trace[-1]["active"].copy(),
        invalidate=lambda: affected(GRAPH, ["binding"]),
        revision=lambda: history(lines),
        full=lambda: history(lines, True),
        stream=lambda: stream(lines),
        recovery=lambda: recover(script, "adaptive", 3),
        validation=lambda: matches("protect", "blue", p),
        read=lambda: parse(t, "standalone"),
    )
    costs = {}
    for key, fn in stages.items():
        n = 64 if key in ("revision", "full") else 1024
        start = clock()
        for _ in range(n):
            fn()
        ns = (clock() - start) / n
        tracemalloc.start()
        obj = fn()
        costs[key] = [ns, tracemalloc.get_traced_memory()[1], len(json.dumps(obj))]
        tracemalloc.stop()
    return dict(scaling=data, windows=windows, stages=costs)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
