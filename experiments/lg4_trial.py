# SPDX-License-Identifier: MPL-2.0
import random
from time import perf_counter_ns as now
from lg4 import (
    Graph,
    accept,
    lesson,
    recursive,
    require,
    pack,
    identify,
    chain,
    correction,
    RULES,
    shape,
)


def population(seed):
    rng = random.Random(seed)
    prefix = "N" + str(rng.getrandbits(60))
    names = [prefix + "x" + str(i) for i in range(rng.choice([24, 96, 384]))]
    rows = {
        k: ["flower", rng.choice(["red", "blue", "purple"]), rng.randrange(3, 11)]
        for k in names
    }
    leaf = names[0]
    root = leaf
    for i in range(1, rng.randrange(3, 9)):
        extra = rng.sample(names[10:20] + names[:i], rng.randint(1, 3))
        rows[names[i]] = [
            "group",
            [root, rng.randint(1, 3)],
            *[[x, rng.randint(1, 2)] for x in extra],
        ]
        root = names[i]
    q = ["group", [root, rng.randrange(2, 5)], [names[1], rng.randrange(1, 4)]]
    rng.shuffle(names)
    return rng, {k: rows[k] for k in names}, leaf, q


def warm(size):
    start = now()
    index = {"form" + str(i): [i] for i in range(size)}
    setup = now() - start
    keys = ["form" + str(i % 100) for i in range(1000)]
    batches = []
    for j in range(6):
        start = now()
        for key in keys:
            value = index[key][0]
        elapsed = now() - start
        require(value == 99)
        if j:
            batches.append(elapsed / len(keys))
    return setup, batches


def run(seed):
    rng, rows, leaf, q = population(seed)
    start = now()
    g = Graph(rows)
    acquire = now() - start
    roots = [k for k, _ in q[1:]]
    active = g.closure(roots)
    new = [*rows[leaf][:2], rows[leaf][2] + 1]
    results = {}
    for mode in (
        ["selective", "rebuild", "invalidate"]
        if seed % 2
        else ["rebuild", "selective", "invalidate"]
    ):
        copy = Graph(rows)
        start = now()
        if mode == "rebuild":
            copy = Graph({**copy.rows, leaf: new})
            count = len(rows)
        else:
            count = copy.repair(leaf, new, mode == "invalidate")
        service = copy.serve(q)
        elapsed = now() - start
        results[mode] = [elapsed, count, service, copy.cache]
    local = {
        k: v
        for k, v in rows.items()
        if v[0] == "flower" and rng.random() < (seed % 5) / 5
    }
    transfers = {}
    for mode in ("full", "root", "recursive", "selective"):
        start = now()
        message = lesson(g, roots, local, mode)
        sent = now()
        try:
            student = accept(message, local)
            output = student.serve(q)
        except ValueError:
            if mode != "root":
                raise
            output = None
        transfers[mode] = [
            len(message),
            output,
            sent - start,
            now() - sent,
            len(json_records(message)),
        ]
    # Separate controls with different input contracts.
    import json

    start = now()
    expanded = pack({k: g.read(k) for k in roots})
    sent = now()
    literals = json.loads(expanded)
    require(
        all(
            type(v) is int and 0 < v <= 10**9
            for d in literals.values()
            for v in d.values()
        )
    )
    transfers["expanded"] = [
        len(expanded),
        flat_service(literals, q),
        sent - start,
        now() - sent,
        len(literals),
    ]
    start = now()
    fresh = Graph(rows)
    transfers["reacquire"] = [0, fresh.serve(q), 0, now() - start, len(rows)]
    start = now()
    pending = roots.copy()
    acquired = local.copy()
    size = 0
    while pending:
        name = pending.pop()
        if name in acquired:
            continue
        request = pack([1, name])
        reply = pack([1, rows[json.loads(request)[1]]])
        size += len(request) + len(reply)
        acquired[name] = json.loads(reply)[1]
        pending.extend(x for x, _ in shape(acquired[name]))
    sent = now()
    transfers["directed"] = [
        size,
        Graph(acquired).serve(q),
        sent - start,
        now() - sent,
        len(acquired) - len(local),
    ]
    target = rng.choice(RULES)
    studies = {}
    for policy in ("random", "active", "fixed", "frequency", "positive", "task"):
        start = now()
        pool, trace = identify(target, policy, rng)
        studies[policy] = [len(trace), pool == [target], now() - start, len(pool)]
    risks = []
    for truth, limit in [((0, 4, 9), 12), (target, 0)]:
        pool, _ = identify(truth, "fixed", rng, limit)
        risks.append(int(len(pool) == 1 and pool[0] != truth))
    query = rng.randrange(12)
    chains = {
        p: chain(target, p, query, rng)
        for p in ("structured", "random", "active", "dictionary", "english")
    }
    invalid = [
        correction(7, *args)
        for args in [
            (6, 8, 8, True, False),
            (7, 8, 8, True, True),
            (7, 8, 8, False, False),
            (7, 9, 8, True, False),
        ]
    ]
    require(correction(7, 7, 8, 8, True, False))
    times = {}
    outputs = {}
    from lg4 import describe, grammar

    sentences = [describe(k, v) for k, v in rows.items()]
    start = now()
    parsed = grammar(sentences)
    times["grammar_import"] = now() - start
    require(parsed == rows)
    flat = dict(g.cache)
    for label, fn in [
        ("graph", lambda: g.serve(q)),
        ("grammar", lambda: recursive(parsed, q)),
        ("recursive", lambda: recursive(rows, q)),
        ("flat", lambda: flat_service(flat, q)),
    ]:
        start = now()
        outputs[label] = fn()
        times[label] = now() - start
    scale = {str(n): warm(n) for n in ([100, 10000] if seed % 2 else [10000, 100])}
    return dict(
        seed=seed,
        boundaries=boundaries(seed),
        size=len(rows),
        depth=max(g.depth.values()),
        active=len(active),
        edges=sum(len(shape(v)) for v in rows.values()),
        storage=len(pack(rows)),
        acquire=acquire,
        times=times,
        outputs=outputs,
        repair=results,
        transfer=transfers,
        learning=studies,
        risks=risks,
        chains=chains,
        invalid=invalid,
        scale=scale,
    )


def json_records(message):
    import json

    return json.loads(message)[2]


def flat_service(index, q):
    out = {}
    for k, m in q[1:]:
        for key, v in index[k].items():
            out[key] = out.get(key, 0) + m * v
    return out


def boundaries(seed):
    """One-factor diagnostics, separate from the service sample."""
    base = dict(size=64, width=2, depth=3, shared=1, changes=1, senses=1, instances=1)
    cases = [base] + [
        {**base, k: v}
        for k, v in dict(
            size=256, width=6, depth=7, shared=2, changes=2, senses=8, instances=4
        ).items()
    ]
    measurements = []
    for config in cases:
        rows = {
            f"x{i}": ["flower", "red", 5 + (i + seed) % 5]
            for i in range(config["size"])
        }
        prev = "x0"
        for i in range(config["depth"]):
            deps = [prev] + [
                "x" + str(1 + j if j < config["shared"] else 10 + i * 6 + j)
                for j in range(config["width"])
            ]
            prev = f"y{i}"
            rows[prev] = ["group", *[[k, 1] for k in deps]]
        start = now()
        copies = [Graph(rows) for _ in range(config["instances"])]
        setup = now() - start
        senses = [prev] + [f"x{j}" for j in range(config["senses"] - 1)]
        start = now()
        visited = set()
        for g in copies:
            visited.update(g.closure(senses))
            values = [g.read(k) for k in senses]
            require(len(values) == len(senses))
        traversal = now() - start
        start = now()
        touched = sum(
            g.repair(f"x{j}", ["flower", "red", 10])
            for g in copies
            for j in range(config["changes"])
        )
        repair = now() - start
        for j in range(config["changes"]):
            rows[f"x{j}"] = ["flower", "red", 10]
        expected = recursive(rows, ["group", [prev, 1]])
        require(all(g.read(prev) == expected for g in copies))
        measurements.append([config, len(visited), touched, setup, traversal, repair])
    return measurements
