# SPDX-License-Identifier: MPL-2.0
"""Block-first reduction. No raw traces needed after audit."""

from collections import defaultdict
from statistics import mean
import numpy as np
from i6_plan import OPEN, DIRECT, GRID
from lg4 import require

C = "disagree"


def reduce_block(jobs, rows, cold):
    cells = defaultdict(list)
    metrics = defaultdict(list)
    signatures = {}
    for (group, j), r in zip(jobs, rows, strict=True):
        m, p, d = j["policy"], j["p"], j["d"]
        ledger = r["ledger"]
        y = int(r["recovered"])
        price = ledger["units"] * 100 + ledger["models"] - 48 + ledger["proposals"]
        key = group + "/" + m
        if group == "curve":
            key += f"/{j['rate']}/{j['budget']}"
        if group == "contrast":
            key += f"/{p}/{j['rate']}"
        if group == "bias":
            key += "/" + j["source"]
        names = [key]
        if group == "main":
            names = [key + f"/P{p}"]
            if p in OPEN:
                names.extend([key, key + f"/domain{d}", key + f"/width{j['n']}"])
            if p in DIRECT:
                names.append(key + "/D")
            if p == 0 and m == "ami":
                cells["false"].append(int(bool(r["rule"])))
        if group == "prediction":
            signatures[d, p, m] = r["fingerprint"]
        for name in names:
            cells[name].append(y)
            for label, v in dict(
                encounter=r["encounter"] > 0,
                recognized=r["recognized"] > 0,
                expanded=r["expanded"] > 0,
                proposed=r["rule"] is not None,
                validated=r["validation"] == 16 and bool(r["rule"]),
                verified=y,
                test=r["correct"] / 32,
                confidence=r["confidence"],
                internal=r["internal"] / max(1, ledger["observed"]),
                honest=r["accurate"] / max(1, ledger["observed"]),
                price=price,
                challenge=ledger["mode"][0],
                resolve=ledger["mode"][1],
                refine=ledger["mode"][2],
                valid=ledger["observed"],
                overrun=price > 6400,
                false_confidence=r["confidence"]
                - r["accurate"] / max(1, ledger["observed"]),
                wrong_revision=bool(r["rule"])
                and (r["correct"] != 32 or r["validation"] != 16),
                strict=y and price <= 6400,
                brier=ledger["brier"] / max(1, ledger["forecasts"]),
                **{k: v for k, v in ledger.items() if k not in ("mode", "brier")},
            ).items():
                metrics[name, label].append(float(v))
    for (d, p, m), v in signatures.items():
        metrics["prediction/" + m, "changed"].append(
            float(v != signatures[d, p, "forecast-iid"])
        )
    x = {k: mean(v) for k, v in cells.items()}

    def main(m):
        return x["main/" + m + "/D"]

    a, b, c, e = map(main, ["passive", "random", C, "ami"])
    f7 = x["main/ami"] - x["main/" + C]
    f10 = x["prediction/forecast-iid"] - x["prediction/forecast-rare"]
    f11 = x["bias/ami/sensor"] - x["bias/ami/self"]
    vec = [
        a,
        b,
        c,
        e,
        100 * (e - c),
        100 * f7,
        100 * (e - x["main/ami/P3"]),
        x["false"],
        100 * f10,
        100 * f11,
        cold["ami"],
        cold[C],
        x["heavy/ami"] - x["heavy/" + C],
        e - a,
        main("irrelevant") - c,
    ]
    for m in ["ami", "passive"]:
        vec.extend(
            x[f"curve/{m}/1000/{n}"]
            for n in GRID + ([2048, 4096, 8192] if m == "passive" else [])
        )
    detail = defaultdict(dict)
    for (name, k), values in metrics.items():
        detail[name][k] = mean(values)
    return vec, detail


def summarize(blocks, scored):
    raw = np.array([v for v, _ in blocks], dtype=float)
    require(len(raw) > 0)
    avg = raw.mean(axis=0)
    rng = np.random.default_rng(381)
    weights = rng.multinomial(
        len(raw), np.full(len(raw), 1 / len(raw)), size=10000
    ) / len(raw)
    samples = np.vstack([avg, weights @ raw])

    def interval(a, alpha=0.05):
        return [float(a[0]), *np.quantile(a[1:], [alpha / 2, 1 - alpha / 2]).tolist()]

    def crossing(start, grid):
        return np.min(
            np.where(samples[:, start : start + len(grid)] >= 0.5, grid, np.inf), axis=1
        )

    active = crossing(15, GRID)
    passive = crossing(23, GRID + [2048, 4096, 8192])
    f = {
        f"F{k:02}": interval(samples[:, i])
        for i, k in enumerate([1, 2, 3, 4, 5, 7, 8, 9, 10, 11])
    }
    valid = np.isfinite(active) & np.isfinite(passive)
    f["F06"] = None
    if valid[0]:
        f["F06"] = (
            interval(1 - active / passive)
            if valid.all()
            else [float(1 - active[0] / passive[0]), None, None]
        )
    saving = 1 - samples[:, 10] / samples[:, 11]
    h = {}
    for name, arr, margin in zip(
        ["H1", "H2", "H3", "H4", "H5", "service", "H6"],
        [
            samples[:, 13],
            samples[:, 5],
            samples[:, 14],
            samples[:, 8],
            samples[:, 9],
            samples[:, 12],
            saving,
        ],
        [0.1, 3, 0.03, 5, 10, -0.02, 0.10],
        strict=True,
    ):
        point, lo, hi = interval(arr, 0.05 / 7)
        decision = "inconclusive"
        if lo > margin:
            decision = "pass"
        elif hi < -abs(margin):
            decision = "inferior"
        elif lo != hi and lo > -margin and hi < margin:
            decision = "equivalent"
        if name == "H6" and h["service"]["decision"] != "pass":
            decision = "unscored"
        h[name] = dict(
            estimate=point, lower=lo, upper=hi, decision=decision if scored else "pilot"
        )
    f["F12"] = (
        interval(saving) if scored and h["service"]["decision"] == "pass" else None
    )
    omitted = raw.sum(axis=0) - raw
    influence = 1 - omitted[:, 10] / omitted[:, 11]
    totals = defaultdict(lambda: defaultdict(float))
    counts = defaultdict(int)
    for _, detail in blocks:
        for name, stats in detail.items():
            counts[name] += 1
            for k, v in stats.items():
                totals[name][k] += v
    detail = {
        name: {k: v / counts[name] for k, v in stats.items()}
        for name, stats in totals.items()
    }
    return dict(
        blocks=len(blocks),
        forecast=f,
        hypotheses=h,
        energy_j=None,
        cold_ns=avg[10:12].tolist(),
        leave_one_out=[float(min(influence)), float(max(influence))],
        censored_resamples=int((~valid[1:]).sum()),
        detail=detail,
    )
