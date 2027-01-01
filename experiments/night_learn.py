# SPDX-License-Identifier: MPL-2.0
"""Learner. No dependency on world generator or evaluation truth."""

from dataclasses import dataclass, asdict
from itertools import combinations
from random import Random
from time import perf_counter_ns as clock
from lg4 import require, pack
import json


@dataclass
class Assessment:
    status: str
    compatible: int
    collision: bool
    reliable: bool
    additional: bool
    probes: int
    checks: int
    rule: list
    history: int
    validation: int
    source: str
    available: int
    support: int
    counterexample: list


def apply(rule, row):
    return int(all(row[j] for j in rule))


def tree(x, y, cols, depth=0):
    if len(set(y)) == 1:
        return y[0]
    if not cols or depth >= 5:
        return None

    def groups(j):
        return [[i for i, r in enumerate(x) if r[j] == b] for b in (0, 1)]

    def impurity(j):
        return sum(
            (s := sum(y[i] for i in g)) * (len(g) - s) / len(g) for g in groups(j) if g
        )

    j = min(cols, key=impurity)
    parts = groups(j)
    if not all(parts):
        return None
    return (
        j,
        *[
            tree(
                [x[i] for i in g],
                [y[i] for i in g],
                [c for c in cols if c != j],
                depth + 1,
            )
            for g in parts
        ],
    )


def traverse(t, row):
    while isinstance(t, tuple):
        t = t[1 + row[t[0]]]
    return t


def learn(mode, x, y, v, z, q, extra, grant, prior, disputed, shuffle, signature):
    start = clock()
    checks = probes = 0
    fitted = []
    status = "unresolved"
    chosen = []
    prediction = [None] * len(q)
    initial = [(0,), (1,)]
    if mode == "no_history":
        x, y = x[:2], y[:2]
    collision = any(
        a[:2] == b[:2] and u != w
        for i, (a, u) in enumerate(zip(x, y))
        for b, w in zip(x[:i], y[:i])
    )

    cols = [i for i, t in enumerate(x[0]) if t is not None]
    if grant is not None and mode not in (
        "never",
        "prefix",
        "frozen_tree",
        "retain",
        "abstain",
    ):
        x, v, q = grant()
        x = x[: len(y)]
        probes += 1
        cols = [i for i, t in enumerate(x[0]) if t is not None]

    def fits(rule, rows, labels, full=False):
        nonlocal checks
        ok = True
        for r, label in zip(rows, labels):
            checks += 1
            if apply(rule, r) != label:
                ok = False
                if not full:
                    break
        return ok

    def finish():
        return (
            prediction,
            asdict(
                Assessment(
                    status,
                    len(fitted),
                    collision,
                    not disputed,
                    grant is not None,
                    probes,
                    checks,
                    list(chosen),
                    len(x),
                    validated,
                    "inherited" if prior is not None else "local",
                    len(cols) + len(cols) * (len(cols) - 1) // 2,
                    sum(apply(chosen, r) == label for r, label in zip(x, y))
                    if chosen
                    else 0,
                    next(
                        (
                            [i, j]
                            for i, r in enumerate(x)
                            for j, s in enumerate(x[:i])
                            if r[:2] == s[:2] and y[i] != y[j]
                        ),
                        [],
                    )
                    if collision
                    else [],
                )
            ),
            clock() - start,
        )

    validated = 0
    if mode == "abstain" or (disputed and mode not in ("prefix", "retain")):
        status = "clarify" if disputed else "abstain"
        return finish()
    if mode == "retain" and prior is not None:
        chosen = [prior]
        prediction = [apply(chosen, r) for r in q]
        status = "retain"
        return finish()
    if mode in ("prefix", "retain"):
        fitted = initial.copy()
        for row, label in zip(x, y):
            fitted = [h for h in fitted if fits(h, [row], [label])]
            if len(fitted) <= 1:
                break
        if len(fitted) == 1:
            chosen = fitted[0]
            prediction = [apply(chosen, r) for r in q]
            status = "first fit"
        return finish()
    if mode in ("tree", "frozen_tree"):
        if mode == "tree":
            x = x + extra[0][:4]
            y = y + extra[1][:4]
        t = tree(x, y, cols if mode == "tree" else [0, 1])
        validated = len(v)
        if all(traverse(t, r) == label for r, label in zip(v, z)):
            prediction = [traverse(t, r) for r in q]
            status = "validated tree"
        return finish()
    fitted = [h for h in initial if fits(h, x, y)]
    if extra[0] and mode not in ("never", "prefix", "retain", "frozen_tree"):
        order = list(range(len(extra[0])))
        if mode != "fixed":
            order.sort(key=lambda i: extra[0][i][0] == extra[0][i][1])
        ids = order[:4]
        x = x + [extra[0][i] for i in ids]
        y = y + [extra[1][i] for i in ids]
        probes += len(ids)
        fitted = [h for h in fitted if fits(h, x, y)]
    if len(fitted) > 1 and mode not in ("never", "fixed"):
        # Choose at most one licensed training example where current readings differ.
        for r, label in zip(x, y):
            if r[0] != r[1]:
                probes += 1
                fitted = [h for h in fitted if apply(h, r) == label]
                break
    if mode in (
        "always",
        "exhaustive",
        "short",
        "feature",
        "random",
        "untyped",
        "gain",
    ) or (not fitted and mode != "never"):
        singles = [(i,) for i in cols]
        pairs = list(combinations(cols, 2))
        candidates = singles + ([] if mode == "single" else pairs)
        if mode == "feature":
            candidates = singles
        if mode == "random":
            Random(shuffle).shuffle(candidates)
        if mode == "untyped":
            # Linear dispatch instead of the index over applicable signatures.
            signatures = [(j, t) for j in cols for t in ("vector", "network", "span")]
            candidates = [(j,) for j, t in signatures if t == signature] + pairs
            probes += len(signatures)
        if mode in ("gain", "feature"):

            def rank(h):
                nonlocal checks
                checks += len(x)
                if mode == "gain":
                    return abs(len(x) - 2 * sum(apply(h, r) for r in x))
                return sum(apply(h, r) != label for r, label in zip(x, y))

            candidates.sort(key=rank)
        order = list(range(len(x)))
        if mode in ("directed", "single", "untyped", "no_validation", "no_history"):
            # Check collisions before the remaining observations.
            groups = {}
            for i, r in enumerate(x):
                groups.setdefault(tuple(r[:2]), {}).setdefault(y[i], i)
            front = [i for g in groups.values() if len(g) > 1 for i in g.values()]
            order = list(dict.fromkeys(front + order))
        rows = [x[i] for i in order]
        labels = [y[i] for i in order]
        fitted = []
        for h in candidates:
            probes += 1
            if fits(h, rows, labels, mode == "exhaustive"):
                fitted.append(h)
                if mode not in ("exhaustive", "always", "short"):
                    break
    if not fitted:
        status = "inconsistent evidence" if collision else "no fit"
        return finish()

    def consensus(r):
        values = {apply(h, r) for h in fitted}
        return values.pop() if len(values) == 1 else None

    if mode != "no_validation":
        validated = len(v)
        if any(consensus(r) != label for r, label in zip(v, z)):
            status = "validation veto"
            return finish()
    prediction = [consensus(r) for r in q]
    chosen = fitted[0] if len(fitted) == 1 else []
    status = (
        "shared consequences"
        if not chosen
        else "validated"
        if validated
        else "unchecked"
    )
    return finish()


def receive(packet, v, z, q):
    version, rule = json.loads(packet)
    require(
        version == 1
        and 1 <= len(rule) <= 2
        and all(
            type(i) is int and 0 <= i < len(v[0]) and v[0][i] is not None for i in rule
        )
    )
    require(all(apply(rule, r) == label for r, label in zip(v, z)))
    return [apply(rule, r) for r in q]


def teach(rule):
    return pack([1, rule])
