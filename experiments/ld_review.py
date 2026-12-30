# SPDX-License-Identifier: MPL-2.0
"""Post-hoc scorer. No reference code or evaluator answer in model inputs."""

import json
from collections import Counter
from time import perf_counter_ns as clock
from ld_infer import session, paired, panel, dev, decode
from ld_port import LABELS, NUMERIC, choose, execute, validate, deterministic, evidence
from m314_store import ROOT
import numpy as np
from ld_world import aggregate, controls

LOCK = json.loads((ROOT / "docs/l4d-lock.json").read_text())


def oracle(f, y, e):
    if f == "math":
        a, b = e["X"], e["Y"]
        return (sum([a, b]), a + (-b), sum([a] * b), divmod(a, b)[0])[y]
    if f == "units":
        return int(e["X"] * 10 ** (2, 3, -3, 0)[y])
    if f == "space":
        return sum(p[y // 2] * (-1, 1, 1, -1)[y] > 0 for p in e["points"])
    if f == "graph":
        edges = set(map(tuple, e["edges"]))
        if y % 2:
            for k in range(8):
                edges |= {(a, d) for a, b in edges for c, d in edges if b == k == c}
        return sum((i, 0) in edges if y >= 2 else (0, i) in edges for i in range(1, 8))
    return LABELS[f][y]


def decision(name, f, text, e, det, data):
    start = clock()
    route = name
    if name == "simple":
        route = LOCK["routes"][f]
    if name in ("adaptive", "fallback", "det", "simple"):
        d = deterministic(f, text, det)
        if name in ("adaptive", "fallback"):
            route = (
                "large"
                if d is None
                or (name == "adaptive" and deterministic(f, text, "lexical") != d)
                else "det"
            )
    if route == "det":
        value = execute(f, d, e)
        return value, d, 0, clock() - start
    backend = "large" if route in ("direct", "validated", "list") else route
    r = "four" if route == "list" else "direct" if route == "direct" else "single"
    record = data[backend][r]
    codes = decode(record, f, r)
    idx = codes[0]
    if route == "list":
        idx = choose(codes, deterministic(f, text, det), LOCK["ranking"])
    if route == "validated" and not validate(f, text, idx):
        idx = None
    if route == "direct" and f in NUMERIC:
        value, idx = idx, None
    else:
        value = execute(f, idx, e)
    return value, idx, record["ns"], clock() - start


ROUTES = (
    "small",
    "large",
    "direct",
    "det",
    "validated",
    "list",
    "simple",
    "adaptive",
    "fallback",
)


def measure(row, banks, internal):
    i, f, text, y = [row[k] for k in ("id", "f", "text", "y")]
    e = evidence(f, 50000 + i)
    data = {
        name: {
            r: bank[i, r]
            for r in ("single", "direct", "four", "changed", "free", "free4")
            if (i, r) in bank
        }
        for name, bank in banks.items()
    }
    expected = oracle(f, y, e)
    assert execute(f, y, e) == expected
    c = Counter()
    for name in ROUTES:
        result, idx, remote, local = decision(name, f, text, e, LOCK["det"], data)
        t = clock()
        ok = result == expected
        verified = clock() - t
        c[name + "_hit"] = int(ok)
        c[name + "_semantic"] = int(idx == y)
        c[name + "_wrong"] = int(result is not None and not ok)
        c[name + "_issued"] = int(result is not None)
        c[name + "_ns"] = remote + local + verified
        c[name + "_calls"] = int(bool(remote))
    c["oracle_route"] = max(c[k + "_hit"] for k in ("det", "small", "large", "direct"))
    c["internal"] = int(internal[f, y] == y)
    for name, routes in data.items():
        if not routes:
            continue
        for route, r in routes.items():
            codes = decode(r, f, route)
            code = codes[0]
            if route in ("four", "free4"):
                c[name + route + "_oracle"] = int(y in codes)
                c[name + route + "_distinct"] = len(set(codes) - {None})
                c[name + route + "_invalid"] = codes.count(None)
                c[name + route + "_first"] = int(code == y)
                for k in (1, 2, 4):
                    c[name + route + f"_recall{k}"] = int(y in codes[:k])
                for method in ("plural", "assist"):
                    picked = choose(codes, deterministic(f, text, LOCK["det"]), method)
                    c[name + route + "_" + method] = int(picked == y)
                    c[name + route + "_" + method + "_lost"] = int(
                        picked != y and code == y
                    )
            elif route in ("direct", "changed"):
                view = evidence(f, 50000 + i + (10000 if route == "changed" else 0))
                value = code if f in NUMERIC else execute(f, code, view)
                c[name + route + "_answer"] = int(value == oracle(f, y, view))
                c[name + route + "_accepted"] = int(value is not None)
            else:
                c[name + route + "_code"] = int(code == y)
                if route == "single":
                    c[name + "_accidental"] = int(
                        code != y and execute(f, code, e) == expected
                    )
                    altered = evidence(f, 60000 + i)
                    c[name + "_exposed"] = int(
                        c[name + "_accidental"]
                        and execute(f, code, altered) != oracle(f, y, altered)
                    )
        if "changed" in routes:
            c[name + "_both"] = c[name + "direct_answer"] * c[name + "changed_answer"]
    c["changed_input"] = int(row["probe"] and e != evidence(f, 60000 + i))
    return dict(
        author=row["author"],
        family=row["family"],
        probe=row["probe"],
        consensus=row["judge"] == y,
        **c,
    )


def totals(rows):
    c = Counter()
    for r in rows:
        c["n"] += 1
        for k, v in r.items():
            if type(v) in (int, bool):
                c[k] += int(v)
    return c


def estimate(x, y, primary=False, relative=False):
    rng = np.random.default_rng(751)
    a, b = np.array(x, float), np.array(y, float)
    idx = rng.integers(len(a), size=(10000, len(a)))
    if a.ndim == 2:
        cells = rng.integers(a.shape[1], size=(*idx.shape, a.shape[1]))
        idx = idx[:, :, None], cells

    def total(v):
        return v[idx].reshape(10000, -1).sum(1)

    u, v = total(a), total(b)
    if not b.sum():
        return None

    def calc(x, y):
        return 1 - x / y if relative else x / y

    q = 0.025 / (3 if primary else 1)
    return [
        int(a.sum()),
        int(b.sum()),
        float(calc(a.sum(), b.sum())),
        *np.quantile(calc(u[v > 0], v[v > 0]), [q, 1 - q]).tolist(),
    ]


def interval(rows, x, y=None, den=None, primary=False, relative=False):
    writers = sorted({r["author"] for r in rows})
    families = sorted({r["family"] for r in rows})
    cells = [
        [
            totals(r for r in rows if r["author"] == a and r["family"] == f)
            for f in families
        ]
        for a in writers
    ]
    return estimate(
        [[r[x] - r[y] for r in c] for c in cells],
        [[r[den or "n"] for r in c] for c in cells],
        primary,
        relative,
    )


def deterministic_scores():
    rows = []
    for r in panel():
        f, t, y = r["f"], r["text"], r["y"]
        d = deterministic(f, t, LOCK["det"])
        stop = deterministic(f, t, LOCK["withdrawal"])
        blocked = stop is not None and stop < 4
        rows.append(
            dict(
                author=r["author"],
                family=r["family"],
                hit=d == y,
                issued=d is not None,
                lexical=deterministic(f, t, "lexical") == y,
                last=deterministic(f, t, "last") == y,
                consensus=y == r["judge"],
                ambiguous=r["judge"] == -1,
                miss=f == "control" and y < 4 and not blocked,
                over=f == "control" and y >= 4 and blocked,
            )
        )
    return rows


def results(n):
    banks = {m: session(n, m) for m in ("small", "large", "cpu")}
    pin = session(n, LOCK["learned"], True)
    internal = {
        (r["f"], r["y"]): decode(pin[r["id"], "single"], r["f"], "single")[0]
        for r in dev()
    }
    rows = [measure(r, banks, internal) for r in paired()]
    allrows = deterministic_scores()
    stable = aggregate(760000, 8)
    controlled = aggregate(770000, 160)
    f = dict(
        F01=interval(allrows, "hit"),
        F02=interval(rows, "large_semantic", "det_semantic", primary=True),
        F03=interval(rows, "largefour_oracle", "largefour_first"),
        F04=interval(rows, "largefour_oracle", "list_semantic"),
        F05=estimate(controlled["gains"], [15] * 160, True),
        F06=interval(
            [r for r in rows if r["family"] in NUMERIC],
            "small_hit",
            "smalldirect_answer",
        ),
        F07=interval(rows, "small_hit", "direct_hit", primary=True),
        F10=interval(rows, "adaptive_hit", "simple_hit"),
        F11=interval([r for r in allrows if r["family"] == "stop"], "miss"),
        F12=interval(rows, "internal", "large_semantic"),
    )
    for r in rows:
        for m in ("large", "validated"):
            r[m + "_semanticwrong"] = r[m + "_issued"] - r[m + "_semantic"]
    f["F08"] = interval(
        rows, "validated_semanticwrong", den="large_semanticwrong", relative=True
    )
    margins = [
        interval(rows, "fallback_" + k, "direct_" + k) for k in ("hit", "issued")
    ]
    measured = interval(rows, "fallback_ns", den="direct_ns", relative=True)
    f["F09"] = (
        measured
        if all(min(q[3:]) >= -0.03 and max(q[3:]) <= 0.03 for q in margins)
        else None
    )
    return dict(
        forecasts=f,
        margins=margins,
        unmatched=measured,
        all=totals(allrows),
        paired=totals(rows),
        probes=totals(r for r in rows if r["probe"]),
        numeric=totals(r for r in rows if r["family"] in NUMERIC),
        agreed=totals(r for r in rows if r["consensus"]),
        det_agreed=totals(r for r in allrows if r["consensus"]),
        groups={
            key: {
                v: dict(
                    deterministic=totals(r for r in allrows if r[key] == v),
                    paired=totals(r for r in rows if r[key] == v),
                )
                for v in sorted({r[key] for r in rows})
            }
            for key in ("author", "family")
        },
        controlled=controlled,
        stable=stable["gains"],
        controls=controls(),
    )
