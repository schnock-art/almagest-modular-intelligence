"""Exploratory equal-quality route timings and dependency edits."""

import json, sys
from time import perf_counter_ns as now
from m314_store import encode
from a43_learn import learn, grammar, execute, SPACE, bit, choose, update
from a43_trial import records
from a43_world import world, outcome
from a43_cost import measure, Package


def network(x):
    # Symmetric physical links vs directed precedence. Two-step routes carry a common bottleneck.
    edges = [(0, 1), (1, 3), (0, 2), (2, 3), (1, 2), (3, 0), (3, 2)]
    graph = [(a, b) for i, (a, b) in enumerate(edges) if bit(x, i)]

    def reach(arcs):
        seen = {0}
        for _ in range(4):
            seen.update([b for a, b in arcs if a in seen])
        return int(3 in seen)

    directed = reach(graph)
    connected = reach(graph + [(b, a) for a, b in graph])
    # Trace the output of a composition, and an intermediate trace.
    z = 1
    trace = []
    for i in range(3):
        z = 2 * z if bit(x, i) else z + 1
        trace.append(z)
    return directed, connected, int(z == 6), int(trace[1] == 3)


def paired():
    labels = [network(x) for x in SPACE]
    goals = list(zip(*labels))
    return dict(
        representable=[learn(enumerate(y)).bit_count() for y in goals],
        disagree=[sum(a != b for a, b in zip(goals[i], goals[i + 1])) for i in (0, 2)],
        indirect=[
            sum(
                sum(a != b for a, b in zip(labels[x], labels[x ^ (1 << i)])) > 1
                for x in SPACE
            )
            // 2
            for i in range(7)
        ],
    )


def stage(f, k=64):
    a = now()
    for _ in range(k):
        f()
    return (now() - a) / k


def timed(n):
    _, rows = records(n)
    grammar.cache_clear()
    t = now()
    codes, forms, _ = grammar()
    cold = now() - t
    r = next(r for r in rows if r["level"] == 5)
    m = learn(r["initial"])
    x = r["modes"]["split"]["log"][0][0]
    y, _, _ = world(r["seed"], r["domain"], 5)
    code = codes[r["modes"]["split"]["index"]]
    probes = list(SPACE)[:16]
    phases = dict(
        choose=stage(lambda: choose(m, SPACE, 0, "split")),
        revision=stage(lambda: update(m, x, y[x])),
        validate16=stage(lambda: all([execute(code, i) == y[i] for i in probes])),
        hypothesis=stage(lambda: learn(r["initial"])),
        materialise=stage(lambda: tuple(bit(x, i) for i in range(7))),
    )
    # Longer gross windows for submillisecond jobs. Include construction/extraction from the same bit input.
    try:
        p = Package()
    except (AttributeError, OSError):
        p = None
    out = []
    try:
        for d in ("network", "garden", "allocation"):
            r = next(r for r in rows if r["level"] == 5 and r["domain"] == d)
            y, order, j = world(r["seed"], d, 5)
            c = codes[r["modes"]["split"]["index"]]
            pos = {x for x in SPACE if y[x]}
            methods = dict(
                direct=lambda x: outcome(d, 5, tuple(bit(x, i) for i in order), j),
                rule=lambda x: execute(c, x),
                all=y.__getitem__,
                positive=lambda x: int(x in pos),
            )
            for name, f in methods.items():
                assert [f(x) for x in SPACE] == y
                loops = {"direct": 512, "rule": 4096, "all": 32768, "positive": 16384}[
                    name
                ]
                v, cost = measure(
                    p, lambda: sum(f(i) for _ in range(loops) for i in SPACE)
                )
                assert v == sum(y) * loops
                out.append(
                    [
                        d,
                        name,
                        loops * 128,
                        len(
                            encode(
                                dict(rule=c, positive=sorted(pos), all=y, direct=[])[
                                    name
                                ]
                            )
                        ),
                        *cost,
                    ]
                )
    finally:
        if p:
            p.close()
    return dict(
        setup=cold,
        phases=phases,
        windows=out,
        pairs=paired(),
        sizes=[len(encode(codes[i])) for i in range(5)],
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(timed(int(sys.argv[1]))))
