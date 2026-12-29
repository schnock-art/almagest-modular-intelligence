# SPDX-License-Identifier: MPL-2.0
"""Clustered contrasts over complete scenes, with grammar and meaning breakdowns."""

from collections import Counter, defaultdict
import numpy as np
from ling_trial import select, records, catalogue
from ling_world import PANELS


def review(n, run=False):
    dev = select(n, run)
    u, g = dev["unaided"], dev["gate"]
    assert (u, g) == ("grammar", "strict")
    if run:
        for panel in ("smoke", "cal"):
            list(records(n, panel, True))
    stable = sum(
        x["scores"][g]["faith"] for r in records(n, "stable", run) for x in r["items"]
    )
    frames = defaultdict(Counter)
    meanings = defaultdict(Counter)
    totals = defaultdict(Counter)
    diagnostics = Counter()
    blocks = []
    for row in records(n, "fresh", run):
        c = Counter()
        for item in row["items"]:
            scores = item["scores"]
            family, slot = item["family"], item["slot"]
            for method, v in scores.items():
                totals[method].update(v)
            for summary in (frames[slot], meanings[family]):
                summary.update(scores[g])
                summary["n"] += 1
            ok = scores[g]["faith"]
            if slot in ("passive", "cleft", "ellipsis"):
                c["held"] += ok
            c[slot] += ok
            if family == "reference":
                c["assisted"] += scores["raw"]["faith"] - scores[u]["faith"]
                c["reference_n"] += 1
                if len(item["options"]) == 2:
                    c["available"] += 1
                    c["bound"] += scores["raw"]["faith"] - scores[u]["faith"]
            if slot == "essential":
                c["kept"] += item["preserved"] and not scores[g]["sent"]
            c["looks"] += scores[u]["match"]
            c["misleading"] += scores[u]["match"] - scores[u]["faith"]
            c["raw_bad"] += scores["raw"]["wrong"]
            c["prevented"] += scores["raw"]["wrong"] - scores[g]["wrong"]
            c["coverage"] += ok - scores["raw"]["faith"]
            diagnostics["bytes"] += item["size"]
            diagnostics["nodes"] += item["nodes"]
            diagnostics["legacy_parse"] += item["legacy"] is not None
            diagnostics["parse_ns"] += item["parse_ns"]
        blocks.append(c)
    index = np.random.default_rng(44017).integers(0, len(blocks), (10000, len(blocks)))
    forecast = {}

    def record(label, a, b, primary=False):
        def val(c, f):
            return c[f] if isinstance(f, str) else f(c) if callable(f) else f

        x, y = np.array([[val(c, a), val(c, b)] for c in blocks], float).T
        top, bot = x[index].sum(1), y[index].sum(1)
        q = 0.025 / (3 if primary else 1)
        forecast[label] = [
            int(x.sum()),
            int(y.sum()),
            *[
                round(float(z), 6)
                for z in (
                    x.sum() / y.sum(),
                    *np.quantile(top[bot > 0] / bot[bot > 0], [q, 1 - q]),
                )
            ],
        ]

    cat = catalogue()
    old, new = np.sum(list(cat.values()), axis=0).tolist()
    forecast.update(
        F01=[new, len(cat)], F02=[new - old, len(cat)], F06=None, F11="ling_cost"
    )
    record("F03", "combination", 12, True)
    record("F04", "held", 36)
    record("F05", lambda c: c["held"] - 3 * c["direct"], 36)
    record("F07", lambda c: c["direct"] - c["corrupt"], "direct")
    record("F08", "assisted", "reference_n", True)
    record("F08_both_generated", "bound", "available")
    record("F09", "misleading", "looks")
    record("F10", "kept", 12)
    record("F12", "prevented", "raw_bad", True)
    record("coverage", "coverage", 168)
    return dict(
        forecast=forecast,
        stable=stable,
        panels=PANELS,
        catalogue=cat,
        development=dev,
        frames=frames,
        meanings=meanings,
        arms=totals,
        diagnostics=diagnostics,
    )
