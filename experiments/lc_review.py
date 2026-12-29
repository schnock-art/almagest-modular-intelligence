# SPDX-License-Identifier: MPL-2.0
"""Frozen comparisons. No inference across human authors."""

from collections import Counter
import json
import numpy as np
from lc_language import interpret, PAIRS, OBJECTS
from lc_trial import records, select
from m314_store import ROOT, digest

LOCK = dict(fuzzy="linear", continuous="rank", adaptive="error", simple="direct")


def estimate(x, y, primary=False, median=False, over=0):
    a, b = np.array(x, float), np.array(y, float)
    ix = np.random.default_rng(715).integers(len(a), size=(10000, len(a)))
    op = np.median if median else np.sum
    num, den = op(a[ix], 1), op(b[ix], 1)
    valid = den != 0
    if not op(b):
        return None

    def ratio(a, b):
        return a / b if not over else (a / b - 1) * over

    q = 0.025 / (3 if primary else 1)
    return [
        float(op(a)),
        float(op(b)),
        float(ratio(op(a), op(b))),
        *np.quantile(ratio(num[valid], den[valid]), [q, 1 - q]).tolist(),
    ]


def authored():
    summary = {}
    scores = []
    for file, seal in json.loads((ROOT / "docs/l4c-seal.json").read_text()).items():
        path = ROOT / "target" / file
        if not path.exists():
            path = ROOT / "fixtures/l4c" / file
        blob = path.read_bytes()
        if digest(blob) != seal:
            raise ValueError("panel seal")
        data = json.loads(blob)
        c = Counter()
        cells = []
        for act, templates in PAIRS.items():
            for obj in OBJECTS:
                rows = [t for a, o, t in data if (a, o) == (act, obj)]
                assert len(rows) == 2
                group = []
                for side, texts in (
                    ("internal", [x.format(obj) for x in templates]),
                    ("challenge", rows),
                ):
                    hits = 0
                    for text in texts:
                        pred = interpret(text)
                        ok = pred["objects"] == [obj] and pred["act"] == act
                        hits += ok
                        c[side] += ok
                        if side == "challenge":
                            c["act_" + act] += ok
                            c["noun_" + obj] += ok
                            c["generated_object"] += pred["objects"] == [obj]
                            c["answered"] += bool(pred["act"])
                            c["exact_overlap"] += text in [
                                s.format(obj) for s in templates
                            ]
                    group.append(hits)
                cells.append(group)
        assert len(data) == 48
        scores.append(cells)
        summary[file] = c
    arr = np.array(scores)
    for label, values in zip([*summary, "pooled"], [*arr, arr.sum(0)]):
        a, b = values.T
        den = np.full(24, 4 if label == "pooled" else 2)
        summary.setdefault(label, {})["F03"] = estimate(b, den)
        summary[label]["F04"] = estimate(a - b, den, True)
    return summary


def summarize(rows):
    def col(k):
        return (
            np.array([r[k] for r in rows])
            if isinstance(k, str)
            else np.full(len(rows), k)
        )

    def diff(a, b, n, primary=False):
        return estimate(col(a) - col(b), col(n), primary)

    def rel(a, b, over=-1, median=False):
        return estimate(col(a), col(b), median=median, over=over)

    def equivalent(a, b):
        return all(
            abs((col(a + "_" + v) - col(b + "_" + v)).mean()) <= 0.03 * 14
            for v in ("ok", "covered")
        )

    f = dict(
        F01=diff("linear", "global", 32, True),
        F02=diff("linear", "rank", 32),
        F05=rel("shared_never_asked", "shared_always_asked")
        if equivalent("shared_never", "shared_always")
        else None,
        F06=diff("balanced_consequence_ok", "balanced_random_ok", 14, True),
        F07=diff("balanced_error_ok", "balanced_direct_ok", 14),
        F08=rel("poor_ok", "balanced_error_ok"),
        F09=estimate(col("wrong"), col("failed")),
        F10=diff("retained", "premature", 14),
        F11=rel("adaptive_ns", "simple_ns", 1),
        matched=rel("matched_adaptive", "matched_simple", 1),
        F12=rel("informative_turns", "random_turns", median=True)
        if abs((col("stable_informative") - col("stable_random")).mean()) <= 0.03
        else None,
    )
    totals = Counter()
    for row in rows:
        totals.update(row)
    return dict(blocks=len(rows), forecasts=f, totals=totals)


def review(n, run=False):
    p = select(records(n, "dev", run=run))
    assert p == LOCK
    records(n, "cal", p, run)
    reg = records(n, "regression", p, run)
    fresh = records(n, "fresh", p, run)
    return dict(
        selection=p,
        regression=summarize(reg)["forecasts"],
        authored=authored(),
        **summarize(fresh),
    )
