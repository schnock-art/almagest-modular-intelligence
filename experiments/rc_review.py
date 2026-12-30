# SPDX-License-Identifier: MPL-2.0
"""Clustered paired contrasts and descriptive risk by source."""

import numpy as np
from collections import Counter
from rc_trial import records, samples, evaluate, recover, sealed, FAMILIES


def estimate(x, y, primary=False, relative=False):
    rng = np.random.default_rng(741)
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


def summary(items):
    c = Counter()
    for row in items:
        c["n"] += 1
        for k, v in row.items():
            if k not in ("writer", "family"):
                c[k] += v
    return c


def review(n, run=False):
    panels = records(n, run)
    rows = list(map(evaluate, samples()))
    cells = {
        (a, f): summary(r for r in rows if r["writer"] == a and r["family"] == f)
        for a in "abc"
        for f in FAMILIES
    }

    def score(scope, k, minus=None, den="n", primary=False, relative=False):
        groups = [[cells[a, f] for f in scope] for a in "abc"]
        return estimate(
            [[c[k] - c[minus] for c in group] for group in groups],
            [[c[den] for c in group] for group in groups],
            primary,
            relative,
        )

    main = FAMILIES[:4]
    reply = ("correct", "exclude", "unclear", "filler")
    f = dict(
        F01=score(main, "ok"),
        F02=score(reply, "value", "frozen", primary=True),
        F03=score(main, "internal", "ok"),
        F04=score(("exclude", "protect"), "ok"),
        F05=score(("edit",), "ok"),
        F06=score(("correct",), "ok", "last", primary=True),
        F07=score(FAMILIES, "wrong", den="raw_wrong", relative=True),
        F08=score(("extra",), "detected"),
    )
    f["F09"] = score(("filler",), "committed", relative=True)
    blocks = panels["fresh"]
    f["F10"] = estimate(
        [r["typed"] - r["flat"] for r in blocks], [3] * len(blocks), True
    )
    f["F11"] = estimate(
        [r["local"] for r in blocks], [r["full"] for r in blocks], relative=True
    )
    scripts = sealed("recovery")
    assert len(scripts) == 40
    recovery = {}
    for m in (
        "adaptive",
        "hold",
        "immediate",
        "repeat",
        "rephrase",
        "narrow",
        "contrast",
        "confirm",
        "preview",
    ):
        values = {}
        for limit in (1, 2, 3, 5):
            totals = Counter()
            hits = []
            for s in scripts:
                r = recover(s, m, limit)
                ok = r["value"] == s["target"]
                if s["recoverable"]:
                    hits.append(int(ok))
                totals.update(
                    dict(
                        ok=int(ok),
                        wrong=int(r["value"] is not None and not ok),
                        turns=len(r["trace"]),
                        effort=r["spent"],
                        remaining=r["remaining"],
                    )
                )
            values[limit] = hits
            recovery[f"{m}{limit}"] = dict(
                totals, eligible=len(hits), resolved=sum(hits)
            )
        if m == "adaptive":
            f["F12"] = estimate(np.subtract(values[3], values[1]), [1] * len(values[1]))
    return dict(
        forecasts=f,
        all=summary(rows),
        authors={a: summary(r for r in rows if r["writer"] == a) for a in "abc"},
        families={k: summary(r for r in rows if r["family"] == k) for k in FAMILIES},
        consensus=summary(r for r in rows if r["consensus"]),
        consensus_main=summary(
            r for r in rows if r["consensus"] and r["family"] in main
        ),
        cells={a + "_" + k: c["ok"] for (a, k), c in cells.items()},
        controlled=sum(map(Counter, blocks), Counter()),
        recovery=recovery,
    )
