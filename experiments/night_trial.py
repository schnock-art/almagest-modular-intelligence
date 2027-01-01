# SPDX-License-Identifier: MPL-2.0
from time import perf_counter_ns as clock
import random
from lg4 import Graph, require, pack
from night_world import episode
from night_learn import learn, receive, teach, apply

MODES = "directed prefix never frozen_tree tree exhaustive short feature random gain untyped single always fixed abstain no_history no_validation retain".split()


def trial(worker, seed, d, p, rate):
    public, truth, cost, columns = episode(worker, seed, d, p, rate)
    if p == 5:
        require(public["q"][::2] == public["q"][1::2])
    results = {}
    predictions = {}
    # A retained independent garden witness remains outside the inherited rule.
    if p == 11:
        from lg4_gallery import garden

        # Only an inert index crosses the teacher boundary.
        lesson = teach([0])
        require(
            receive(lesson, public["x"][:2], public["y"][:2], public["x"][:2])
            == public["y"][:2]
        )
        import json

        public["prior"] = json.loads(lesson)[1][0]
        control = Graph(garden()).read("Schnockergarten")
        require(control["red petals"] == 84)
    timing = {"acquire": cost}
    for mode in MODES:
        pred, trace, elapsed = learn(mode, **public, shuffle=seed % 997)
        predictions[mode] = "".join("?" if a is None else str(a) for a in pred)
        wrong = sum(a is not None and a != b for a, b in zip(pred, truth))
        results[mode] = [
            int(pred == truth),
            wrong,
            pred.count(None),
            trace["checks"],
            trace["probes"],
        ]
        timing[mode] = elapsed
        if mode == "directed":
            selected = trace
            if p == 11:
                require(Graph(garden()).read("Schnockergarten") == control)
            if p == 11 and pred == truth:
                start = clock()
                packet = teach(trace["rule"])
                require(receive(packet, public["v"], public["z"], public["q"]) == truth)
                timing["teach"] = clock() - start
            if p in (2, 3):
                require(trace["collision"])
    # Separate supplied vocabulary diagnostic, never visible during search.
    if p != 5:
        obs = public["q"] if public["grant"] is None else public["grant"]()[2]
        factors = {0: [0], 1: [0], 3: [2, 3], 4: [4], 7: [0, 2], 9: [0]}.get(p, [2])
        if p == 2:
            factors = [random.Random(seed).choice([2, 3])]
        rule = [columns.index(j) for j in factors]
        require([apply(rule, r) for r in obs] == truth)
    return dict(
        truth="".join(map(str, truth)),
        predictions=predictions,
        domain=d,
        p=p,
        rate=rate,
        n=len(truth),
        results=results,
        assessment=selected,
        selected=[columns[j] for j in selected["rule"]],
        timing=timing,
    )


def economics(seed):
    n = [32, 128, 512][seed % 3]
    depth = 2 + seed % 5
    rows = {f"x{i}": ["flower", "red", 7] for i in range(n)}
    for i in range(depth):
        rows[f"g{i}"] = ["group", [f"g{i - 1}" if i else "x0", 2]]
    changed = {**rows, "x0": ["flower", "red", 8]}
    arm = {}
    for mode in ["full", "selective"] if seed % 2 else ["selective", "full"]:
        start = clock()
        g = Graph(rows)
        require(g.read(f"g{depth - 1}")["red petals"] == 7 * 2**depth)
        setup = clock()
        if mode == "full":
            g = Graph(changed)
        else:
            g.repair("x0", changed["x0"])
        for k in rows:
            expected = (
                (8 if k == "x0" else 7)
                if k.startswith("x")
                else 8 * 2 ** (int(k[1:]) + 1)
            )
            require(g.read(k)["red petals"] == expected)
        check = clock()
        for _ in range(100):
            require(g.read(f"g{depth - 1}")["red petals"] == 8 * 2**depth)
        end = clock()
        arm[mode] = [end - start, setup - start, check - setup, end - check]
    rule = (0,)
    evidence = [([0, 1], 0), ([1, 0], 1)]

    def serve(row, monitor):
        if monitor and any(apply(rule, r) != v for r, v in evidence):
            return None
        return apply(rule, row)

    for monitor in (bool(seed % 2), not bool(seed % 2)):
        require(serve([1, 0], monitor) == 1)
        counts = []
        for size in (1, 10, 100, 1000, 10000):
            start = clock()
            for i in range(size):
                require(serve(evidence[i % 2][0], monitor) == i % 2)
            counts.append(clock() - start)
        arm["warm" if monitor else "bare"] = counts
    return arm


def block(worker, seed):
    cases = [
        trial(worker, seed * 100 + d * 12 + p, d, p, rate)
        for d in range(3)
        for p in range(12)
        for rate in ((0.1, 0.01, 0.001) if p == 7 else (0,))
    ]
    return dict(seed=seed, cases=cases, timing=economics(seed), bytes=len(pack(cases)))
