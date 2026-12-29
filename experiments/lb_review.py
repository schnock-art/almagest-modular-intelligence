# SPDX-License-Identifier: MPL-2.0
"""Each resample draws complete blocks. No turn-level confidence claims."""

from collections import Counter
import numpy as np
from lb_study import selection, records, disposition
from ling_repair import panel

LOCK = dict(
    conservation="ledger",
    structure="goal",
    identity="continuity",
    reuse="selective",
    edits="replay",
)


def summarize(rows, p):
    total = Counter()
    vectors = []
    for r in rows:
        c = Counter()
        for v in r["loss"]:
            if not v["valid"]:
                c["loss"] += 1
                c[
                    "immediate"
                    if v["changed"]
                    else "delayed"
                    if v["latent"]
                    else "contract_only"
                ] += 1
            for m, (ok, localized, repaired, ns) in v["scores"].items():
                c[m + "_ns"] += ns
                c[m + "_false"] += v["valid"] and not ok
                c[m + "_bad"] += not v["valid"] and ok
                c[m + "_loc"] += localized
                c[m + "_recovered"] += repaired and not v["valid"]
                if ok and not v["valid"]:
                    c[m + "_leak_" + v["slot"]] += 1
        for v in r["transfer"]:
            valid = v["oracle"]
            c["valid"] += valid
            c["misleading"] += not valid
            c["coincident"] += not valid and v["blind"] == v["truth"]
            c["multi"] += v["candidates"] > 1
            c["exhaust"] += v["cut"]
            c["work"] += v["work"]
            for stage, ns in zip(
                ("lookup", "validate", "transfer", "compile"), v["ns"]
            ):
                c[stage] += ns
            for m, ok in v["decisions"].items():
                c[m + "_reject"] += not valid and not ok
                c[m + "_accept"] += valid and ok
            c["faithful"] += (
                valid and v["decisions"][p["structure"]] and v["result"] == v["truth"]
            )
        for target, context, alone in r["bindings"]:
            c["pronouns"] += 1
            c["context_gain"] += int(context == target) - int(alone == target)
        for v in r["identity"]:
            for m, a in v["choices"].items():
                if v["expected"] is None:
                    c[m + "_commit"] += bool(a)
                else:
                    c[m + "_correct"] += disposition(v, m)
                    c[m + "_unclear"] += len(a) != 1
            c["unique"] += v["expected"] is not None
        for m, states in r["sessions"].items():
            c[m + "_whole"] += all(states)
            c[m + "_undo"] += states[12] and states[13]
        for length, services in r["inventory"].items():
            for mode, stats in services.items():
                for k, value in stats.items():
                    if k != "trace":
                        c[length + "_" + mode + "_" + k] += value
        expected = [[0], [5, 6, 7], [5], [6], [4], [5, 6, 7]]
        for a, b in zip(r["theseus"]["questions"], expected, strict=True):
            options = a["alternatives"]
            c["first_wrong"] += b != options[:1]
            c["multi_wrong"] += len(options) == 1 and options != b
            c["multi_exact"] += options == b
            c["multi_ambiguous"] += len(options) > 1
            c["common"] += a["common_count"] == 5
        vectors.append(c)
        total.update(c)
    ix = np.random.default_rng(45121).integers(0, len(rows), (10000, len(rows)))
    forecasts = {}

    def record(k, x, y=1):
        def get(c, a):
            return c[a] if type(a) == str else a(c) if callable(a) else a

        a, b = np.array([[get(c, x), get(c, y)] for c in vectors], float).T
        num, den = a[ix].sum(1), b[ix].sum(1)
        q = 0.025 / (3 if k in ("F01", "F04", "F09") else 1)
        vals = num[den > 0] / den[den > 0]
        forecasts[k] = (
            [
                int(a.sum()),
                int(b.sum()),
                *[
                    round(float(v), 6)
                    for v in (a.sum() / b.sum(), *np.quantile(vals, [q, 1 - q]))
                ],
            ]
            if b.sum()
            else None
        )

    record("F01", lambda c: c["typed_bad"] - c[p["conservation"] + "_bad"], "typed_bad")
    record("F02", p["conservation"] + "_false", "loss")
    record("F03", "faithful", "valid")
    record(
        "F04", lambda c: c[p["structure"] + "_reject"] - c["typed_reject"], "misleading"
    )
    record("F05", "context_gain", "pronouns")
    record("F06", p["identity"] + "_correct", "unique")
    record("F07", p["edits"] + "_whole")
    record("F08", "64_" + p["reuse"] + "_kept", "64_" + p["reuse"] + "_eligible")
    for k, length in (("F09", "64_"), ("F10", "4_")):
        record(
            k,
            lambda c: c[length + "prefix_wall"] - c[length + p["reuse"] + "_wall"],
            length + "prefix_wall",
        )
    record("F11", p["edits"] + "_undo")
    record("F12", lambda c: c["first_wrong"] - c["multi_wrong"], "first_wrong")
    return dict(policies=p, blocks=len(rows), forecasts=forecasts, totals=total)


def review(n, execute=False):
    if execute:
        assert panel()["totals"]["prior"] == 289
        records(n, "smoke", True)
    p = selection(records(n, "development", execute))
    assert p == LOCK
    if execute:
        records(n, "calibration", True)
    stable = summarize(records(n, "stable", execute), p)
    return dict(
        stable=stable["forecasts"], **summarize(records(n, "fresh", execute), p)
    )
