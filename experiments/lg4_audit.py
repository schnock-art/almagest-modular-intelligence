# SPDX-License-Identifier: MPL-2.0
"""Offline reduction. No Graph, dictionary or model calls in the totals oracle."""

import numpy as np
from lg4_trial import population
from lg4 import require


def totals(rows, edges):
    work = edges.copy()
    counts = {}
    used = set()
    while work:
        key, n = work.pop()
        used.add(key)
        op, *args = rows[key]
        if op == "flower":
            color, p = args
            counts[color] = counts.get(color, 0) + n
            label = color + " petals"
            counts[label] = counts.get(label, 0) + p * n
        else:
            work.extend((x, n * m) for x, m in args)
    return counts, used


def score(r):
    _, rows, leaf, q = population(r["seed"])
    expected, active = totals(rows, q[1:])
    require(len(active) == r["active"])
    old = {k: totals(rows, [[k, 1]]) for k in rows}
    rows[leaf][2] += 1
    updated = totals(rows, q[1:])[0]
    unaffected = [k for k, (_, deps) in old.items() if leaf not in deps]
    after = {k: totals(rows, [[k, 1]])[0] for k in rows}
    repair = r["repair"]
    preserved = sum(repair["selective"][3][k] == old[k][0] for k in unaffected)
    valid = all(repair[k][2:] == [updated, after] for k in ("selective", "rebuild"))
    transfer = r["transfer"]
    study = r["learning"]
    graph = int(r["outputs"]["graph"] == expected)
    student = int(transfer["selective"][1] == expected)
    chains = r["chains"]
    return [
        [graph, 1],
        [graph - int(r["outputs"]["recursive"] == expected), 1],
        [preserved, len(unaffected)],
        [repair["rebuild"][0] - repair["selective"][0], repair["rebuild"][0]],
        [study["random"][0] - study["active"][0], study["random"][0]],
        [sum(r["risks"]), 2],
        [transfer["full"][0] - transfer["selective"][0], transfer["full"][0]],
        [student, 1],
        [chains["structured"][0][-1] - chains["random"][0][-1], 1],
        [sum(r["invalid"]), 4],
    ], [
        valid,
        study["active"][1] and study["random"][1],
        student and transfer["full"][1] == expected,
    ]


def summary(records):
    pairs, gates = zip(*(score(r) for r in records))
    data = np.array(pairs, dtype=float)

    def ratio(x):
        return 100 * x[..., 0] / x[..., 1]

    point = ratio(data.sum(axis=0))
    rng = np.random.default_rng(36036)
    draws = np.array(
        [
            ratio(data[rng.integers(len(data), size=len(data))].sum(axis=0))
            for _ in range(2000)
        ]
    )
    limits = np.percentile(draws, [0.5, 99.5], axis=0)
    ledger = {
        f"F{i + 1:02}": [float(v), *limits[:, i].tolist()] for i, v in enumerate(point)
    }
    for i, ok in zip((4, 5, 7), np.all(gates, axis=0)):
        if not ok:
            ledger[f"F{i:02}"] = None
    ledger["F11"] = None

    def stats(vals):
        return dict(
            median_ns=float(np.median(vals)),
            p95_ns=float(np.percentile(vals, 95)),
            per_second=1e9 / float(np.mean(vals)),
        )

    costs = {
        n: stats([v for r in records for v in r["scale"][n][1]])
        for n in ("100", "10000")
    }
    ledger["F12"] = costs["10000"]["median_ns"] / costs["100"]["median_ns"]
    for key in ("graph", "flat", "recursive", "grammar", "grammar_import"):
        costs[key] = stats([r["times"][key] for r in records])
    for key in ("rebuild", "invalidate", "selective"):
        costs[key] = stats([r["repair"][key][0] for r in records])
    costs["acquisition"] = stats([r["acquire"] for r in records])
    service = {k: 0 for k in records[0]["transfer"]}
    arms = {k: 0 for k in records[0]["outputs"]}
    for r in records:
        _, rows, _, q = population(r["seed"])
        answer = totals(rows, q[1:])[0]
        for k in service:
            service[k] += r["transfer"][k][1] == answer
        for k in arms:
            arms[k] += r["outputs"][k] == answer
    for k in service:
        costs["recipient_" + k] = stats([r["transfer"][k][3] for r in records])
    for k in records[0]["learning"]:
        costs["learning_" + k] = stats([r["learning"][k][2] for r in records])
    return dict(
        families=len(records),
        boundaries=[
            dict(
                config=case[0],
                visited=case[1],
                touched=case[2],
                median_ns=np.median(
                    [r["boundaries"][i][3:] for r in records], axis=0
                ).tolist(),
            )
            for i, case in enumerate(records[0]["boundaries"])
        ],
        transfer_hits=service,
        reader_hits=arms,
        transfer_bytes={k: sum(r["transfer"][k][0] for r in records) for k in service},
        chain_hits={
            k: [sum(r["chains"][k][0][i] for r in records) for i in range(5)]
            for k in records[0]["chains"]
        },
        observations={
            k: sum(r["learning"][k][0] for r in records) for k in records[0]["learning"]
        },
        counts=data.sum(axis=0).astype(int).tolist(),
        forecast=ledger,
        costs=costs,
        energy=None,
        means={
            k: float(np.mean([r[k] for r in records]))
            for k in ("active", "size", "depth", "edges", "storage")
        },
    )
