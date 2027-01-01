# SPDX-License-Identifier: MPL-2.0
"""Evaluator-owned scenes. The learner receives only materialized observations."""

from itertools import product
from pathlib import Path
import json
import random
import subprocess
from time import perf_counter_ns as now
from lg4 import require, pack

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "target/release/examples/night.exe"
GRID = list(product((0, 1), repeat=5))


class Worker:
    def __enter__(self):
        self.proc = subprocess.Popen(
            [str(BIN)], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        )
        return self

    def __exit__(self, *args):
        self.proc.stdin.close()
        self.proc.stdout.close()
        self.proc.wait(timeout=10)

    def call(self, requests):
        self.proc.stdin.write(pack(requests) + b"\n")
        self.proc.stdin.flush()
        answer = json.loads(self.proc.stdout.readline())
        require("Ok" in answer, str(answer.get("Err")))
        return answer["Ok"]


def request(name, *inputs):
    return dict(
        schema="ami.a11.v1",
        domain="typed.v1",
        observation="night",
        steps=[dict(op="input", data=x) for x in inputs]
        + [dict(op="math", function=name, args=list(range(len(inputs))))],
    )


def construct(domain, bits, rng):
    a, b, c, d, e = bits
    if domain == 0:
        # Equal angular spacing, one radius per petal. The cyclic residual
        # is a supplied adapter, the Euclidean norm comes from A1.1.
        r = rng.randrange(18, 48)
        radii = [r] * (7 if b else 6)
        if not c:
            radii[rng.randrange(len(radii))] += rng.randrange(1, 6)
        delta = [x - y for x, y in zip(radii, radii[1:] + radii[:1])]
        req = request("norm", {"vector": [{"unit": "pixel", "frame": 0}, delta]})
        return req, (a, len(radii) == 7, len(set(radii)) == 1, d, e)
    if domain == 1:
        n = rng.randrange(4, 11)
        path = rng.sample(range(n), n)
        edges = [[i, j, rng.randrange(1, 8)] for i, j in zip(path, path[1:])]
        if c:
            edges.append([path[-1], path[0], 1])
        if d:
            edges.append([path[0], path[2], 1])
        req = request(
            "weighted_cycle", {"network": dict(nodes=n, directed=True, edges=edges)}
        )
        reach = {(x, y) for x, y, _ in edges}
        for k in range(n):
            reach |= {(i, j) for i, t in reach for s, j in reach if t == k == s}
        return req, (
            a,
            b,
            any(x == y for x, y in reach),
            sum(x == path[0] for x, _, _ in edges) > 1,
            e,
        )
    start = rng.randrange(10000)
    end = start + rng.randrange(2, 50)
    second = rng.randint(start, end) if c else end + rng.randrange(1, 15)
    last = second + (40 if d else 5)
    req = request("overlap", {"span": [start, end]}, {"span": [second, last]})
    return req, (
        a,
        b,
        bool(set(range(start, end + 1)).intersection(range(second, last + 1))),
        last - second > 10,
        e,
    )


def episode(worker, seed, domain, p, rate):
    rng = random.Random(seed)
    target = rng.choice([2, 3]) if p == 2 else 2

    def label(row):
        a, b, c, d, e = row
        if p in (0, 1, 9):
            return a
        if p == 3:
            return c & d
        if p == 4:
            return e
        if p == 7:
            return a & c
        return row[target]

    # Two early observations select a plausible shortcut without
    # exposing any of the remaining history to first-fit.
    prefix = [(0, 1, 0, 0, 0), (1, 0, 1, 1, 1)]
    train = GRID.copy()
    rng.shuffle(train)
    train = prefix + train
    valid = GRID.copy()
    test = GRID.copy()
    rng.shuffle(valid)
    rng.shuffle(test)
    if p == 1:
        train = [x for x in train if x[0] == x[1]]
    if p == 9:
        train, valid, test = (
            [x for x in fold if x[0] == x[1]] for fold in (train, valid, test)
        )
    if p == 6:
        train = [x for x in train if x[0] == x[2]]
    probes = GRID.copy()
    rng.shuffle(probes)
    if p not in (1, 6):
        probes = []
    if p == 7:
        train = []
        for _ in range(64):
            a, b, _, d, e = rng.choice(GRID)
            exception = rng.random() < rate
            train.append((1 if exception else a, b, int(not exception), d, e))
    if p == 5:
        test = [x for x in test for _ in range(2)]
    if p in (5, 8):
        train += [train[0]]
    start = now()
    scenes = [construct(domain, x, rng) for x in train + valid + test + probes]
    values = worker.call([s[0] for s in scenes])
    require(len(values) == len(scenes))
    width = rng.choice([2, 5, 9])
    order = list(range(2, 5 + width))
    rng.shuffle(order)
    columns = [0, 1] + order
    obs = []
    for i, ((_, reference), value) in enumerate(zip(scenes, values)):
        a, b, c, d, e = reference
        require(
            bool(c) == (value == 0 if domain == 0 else value == 1), "A1 disagreement"
        )
        raw = [
            int(a),
            int(b),
            int(value == 0 if domain == 0 else value == 1),
            int(d),
            int(e) if p == 4 else None,
        ] + [rng.randrange(2) for _ in range(width)]
        if p in (5, 8) and i == len(train) - 1:
            raw = obs[0].copy()
            obs.append(raw)
            continue
        obs.append([raw[j] for j in columns])
    cost = now() - start
    if p == 5:
        for i in range(len(train) + len(valid), len(obs) - len(probes), 2):
            obs[i + 1] = obs[i].copy()
    y = list(map(label, train))
    if p in (5, 8):
        y[-1] = 1 - y[0]
    truth = list(map(label, test)) if p != 5 else [0, 1] * (len(test) // 2)
    n = len(train)
    split = n + len(valid)
    grant = None
    if p == 4:
        original = obs

        def grant():
            return original[:n], original[n:split], original[split:]

        obs = [
            [None if j == columns.index(4) else value for j, value in enumerate(row)]
            for row in obs
        ]
    return (
        dict(
            x=obs[:n],
            y=y,
            v=obs[n:split],
            z=list(map(label, valid)),
            q=obs[split : split + len(test)],
            extra=(obs[split + len(test) :], list(map(label, probes))),
            grant=grant,
            prior=0 if p in (10, 11) else None,
            signature=("vector", "network", "span")[domain],
            disputed=p == 8 and seed % 3 != 0,
        ),
        truth,
        cost,
        columns,
    )
