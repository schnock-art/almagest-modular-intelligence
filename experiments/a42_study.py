"""Fixed paired A4.2 study with raw candidate and failure records."""

import subprocess, time
from time import perf_counter_ns as clock

from itertools import permutations
from a12 import BENCH, program, exchange
from m314_store import BASE, encode, digest, signature, save, read, exclusive
from analog import (
    acquire,
    bind,
    cached,
    execute,
    grade,
    mapping,
    profile,
    recipe,
    retrieve,
    transfer,
    validate,
    view,
)
from analog_world import direct, paired, reference, sensitive, show, stream, wake

FAMILIES = ("pipeline", "transit")
ARMS = (
    "goal",
    "random",
    "typed",
    "identity",
    "shape",
    "attribute",
    "exact",
    "mean",
    "minimum",
    "product",
    "weighted",
)


def path(n, b):
    return BASE / "a42" / str(n) / f"{b}.bin"


def pin():
    return digest(
        encode(
            [
                signature(
                    [
                        "docs/a42-protocol.md",
                        "experiments/analog.py",
                        "experiments/analog_world.py",
                        "experiments/a42_study.py",
                    ]
                ),
                digest(BENCH.read_bytes()),
            ]
        )
    )


def misleading(seed, s, t):
    bank = [acquire(s, "spread")]
    canonical = [(v, u, c) if t.reverse else (u, v, c) for u, v, c in t.arcs]
    # Relabel including the actual target root.
    order = [t.root] + [i for i in range(len(t.values)) if i != t.root]
    raw = [(order.index(i), order.index(j), c) for i, j, c in canonical]
    for i in range(11):
        bank.append(
            acquire(
                show(raw, len(order), stream(seed, f"decoy-{i}"), bool(i % 2), 2),
                "spread",
            )
        )
    stream(seed, "library permutation").shuffle(bank)
    return bank


def ledger(w, bank, t, g, origins):
    start = clock()
    first, records, work = retrieve(bank, t, g)
    retrieval = clock() - start
    valid = []
    # Independent evaluation happens only after candidate order freezes.
    for i, k in enumerate(bank):
        refs = (
            reference(k.scene, t, g)
            if k.goal == g and (g == "near" or k.scene.limit == t.limit)
            else set()
        )
        if refs:
            valid.append(i)
        if records[i]["matches"]:
            assert (
                tuple(records[i]["witness"]) in refs
                and len(refs) == records[i]["matches"]
            )
    truth = direct(t, g)
    outcomes = {}
    for name, i in first.items():
        rec = records[i]
        if rec["matches"]:
            p = transfer(bank[i], t, g, rec["witness"])
            outcomes[name] = execute(w, p)
    return dict(
        first=first,
        valid=valid,
        records=records,
        work=work,
        ns=retrieval,
        origins=origins,
        truth=truth,
        outcomes=outcomes,
    )


def mapping_ranks(w, s, t):
    sn, se = view(s, "spread")
    tn, te = view(t, "spread")
    a = profile((sn, se))
    b = profile((tn, te))
    rows = []
    for p in permutations(sorted(tn - {t.root})):
        m = dict(zip(sorted(sn - {s.root}), p))
        m[s.root] = t.root
        scores = [
            sum(a[i] == b[j] for i, j in m.items()) / len(m),
            sum((m[i], m[j]) in te for i, j in se) / len(se),
            sum(10 - abs(s.values[i] - t.values[j]) for i, j in m.items())
            / (10 * len(m)),
        ]
        rows.append((tuple(sorted(m.items())), scores))
    # Use A1.3 to score every candidate, batching eight maps per request.
    actual = []
    for start in range(0, len(rows), 8):
        group = rows[start : start + 8]
        steps = []
        for j, _ in enumerate(group):
            for op in ("minimum", "product"):
                steps.append((op, 3 * j, 3 * j + 1))
                steps.append((op, 3 * len(group) + len(steps) - 1, 3 * j + 2))
        p = program([dict(grade=x) for _, v in group for x in v], *steps)
        values = exchange(w, p)["Ok"]
        actual.extend(
            [
                [values[i + 1]["grade"], values[i + 3]["grade"]]
                for i in range(0, len(values), 4)
            ]
        )
    result = {}
    for j, name in enumerate(("minimum", "product")):
        assert all(
            abs(actual[i][j] - grade(v, name)) < 1e-12 for i, (_, v) in enumerate(rows)
        )
        top = max(range(len(rows)), key=lambda i: actual[i][j])
        result[name] = rows[top][0]
    return result


def time_pair(w, k, t, seed):
    g = k.goal

    def fresh():
        choices, _, cut = mapping(k.scene, t, g)
        assert choices and not cut
        return transfer(k, t, g, choices[0])

    jobs = {
        "fresh": fresh,
        "hit": lambda: transfer(k, t, g, cached(k, t, g)),
        "new": lambda: bind(recipe(g), t, t.root, t.limit),
    }
    order = list(jobs)
    stream(seed, "order").shuffle(order)
    cached.cache_clear()
    base = fresh()
    times = {}
    for name in order:
        f = jobs[name]
        assert f() == base
        cpu = time.process_time_ns()
        start = clock()
        for _ in range(32):
            p = f()
        times[name] = (clock() - start) / 32
        times[name + "_cpu"] = (time.process_time_ns() - cpu) / 32
        assert p == base
    start = clock()
    answer = execute(w, base)
    times["worker"] = clock() - start
    start = clock()
    assert answer == direct(t, g)
    times["verify"] = clock() - start
    return times


def cell(w, b, j):
    seed = 970000 + 100 * b + 10 * j
    family = FAMILIES[j]
    s, t, extra = paired(seed + j, family)
    k = acquire(s, "spread")
    cases = {}
    for name, z, g in [("exact", t, "whole"), ("partial", extra, "spread")]:
        maps, attempts, cut = mapping(s, z, g)
        expected = reference(s, z, g)
        transferred = None
        if maps and not cut and validate(k, z, "spread", maps[0]):
            transferred = execute(w, transfer(k, z, "spread", maps[0]))
        cases[name] = dict(
            maps=maps,
            attempts=attempts,
            cut=cut,
            complete=set(maps) == expected,
            answer=transferred,
            truth=direct(z, "spread"),
        )
    ranks = mapping_ranks(w, s, extra)
    tricky = ledger(w, misleading(seed, s, extra), extra, "spread", [])
    left, right = sensitive(seed + 4)
    trap = {}
    for goal in ("near", "spread"):
        source = acquire(left, goal)
        full, _, cut = mapping(left, right, "whole")
        assert full and not cut
        raw = execute(
            w, bind(source.code, right, dict(full[0])[left.root], source.scene.limit)
        )
        projected, _, cut = mapping(left, right, goal)
        accepted = None
        if projected and not cut and validate(source, right, goal, projected[0]):
            accepted = execute(w, transfer(source, right, goal, projected[0]))
        trap[goal] = dict(
            raw=raw, guarded=accepted, truth=direct(right, goal), map=full[0]
        )
    libraries = [ledger(w, *wake(seed + 5 + m, family, m)) for m in range(3)]
    return dict(
        seed=seed,
        cases=cases,
        ranks=ranks,
        tricky=tricky,
        trap=trap,
        wake=libraries,
        timing=time_pair(w, k, t, seed),
    )


def run(n):
    key = pin()
    with (
        exclusive(BASE / "benchmark.lock"),
        subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w,
    ):
        for b in range(48):
            f = path(n, b)
            if not f.exists():
                start = clock()
                rows = [cell(w, b, j) for j in range(2)]
                save(f, key + str(b), dict(rows=rows, ns=clock() - start))
            read(f, key + str(b), verify_only=True)
        w.stdin.close()
        assert w.wait() == 0
    print("48 blocks complete", key)
