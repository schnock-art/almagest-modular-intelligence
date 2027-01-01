# SPDX-License-Identifier: MPL-2.0
"""Offline point estimates and seed-by-construction block resampling."""

import numpy as np
from iris_world import DIMS
from iris_ambiguity import BUDGET


def pct(xs):
    return float(100 * np.mean(xs)) if xs else None


def block(runs, metric):
    fam = sorted({r["f"] for run in runs for r in run})
    if not fam:
        return dict(n=0, value=None)
    data = np.zeros((len(runs), len(fam), 2))
    for s, run in enumerate(runs):
        for r in run:
            data[s, fam.index(r["f"])] += [metric(r), 1]

    def ratio(arr):
        return float(100 * arr[0] / arr[1]) if arr[1] else None

    rng = np.random.default_rng(34)
    boot = data[
        rng.integers(len(runs), size=(2000, len(runs), 1)),
        rng.integers(len(fam), size=(2000, 1, len(fam))),
    ].sum(axis=(1, 2))
    draws = [ratio(x) for x in boot if x[1]]
    return dict(
        n=int(data[:, :, 1].sum()),
        value=ratio(data.sum(axis=(0, 1))),
        ci=np.percentile(draws, [2.5, 97.5]).tolist(),
        families={str(f): ratio(a) for f, a in zip(fam, data.sum(axis=0))},
        seeds=[ratio(a) for a in data.sum(axis=1)],
    )


def latency(samples):
    a = np.array(samples) / 1000
    return dict(
        median_us=float(np.median(a)),
        p95_us=float(np.percentile(a, 95)),
        serial_per_s=float(1e6 / a.mean()),
    )


def reduce(runs, choice):
    blind = [x["blind"] for x in runs]

    def subset(*kinds):
        return [[r for r in x["ambiguity"] if r["kind"] in kinds] for x in runs]

    mat = subset("material")
    eq = subset("equivalent")
    unsafe = subset("material", "hold")
    large = [x["combo"]["384"] for x in runs]
    matched = [
        [
            dict(r, delta=r["success"] - b["success"])
            for r, b in zip(
                x["combo"]["24"],
                [b for b in x["combo"]["384"] if b["common"]],
                strict=True,
            )
        ]
        for x in runs
    ]

    def get(r, k):
        return r["metrics"][k]

    forecasts = dict(
        F01=block(blind, lambda r: get(r, "role")),
        F02=block(blind, lambda r: get(r, "role") - get(r, choice["direct"])),
        F03=block(mat, lambda r: r["stats"]["structured"][2][0]),
        F04=block(
            mat, lambda r: r["stats"]["structured"][2][0] - r["stats"]["raw"][2][0]
        ),
        F05=block(mat, lambda r: r["detected"]),
        F06=block(unsafe, lambda r: r["wrong"]),
        F07=block(mat, lambda r: r["reply"]),
        F08=block(large, lambda r: int(r["slot"] == r["g"]) - int(r["flat"] == r["g"])),
        F09=block(matched, lambda r: r["delta"]),
        F11=block(blind, lambda r: get(r, "robust")),
        F12=block(large, lambda r: r["success"]),
    )
    times = {}
    for k in runs[0]["times"]:
        rows = [row for x in runs for row in x["times"][k]]
        times[k] = dict(
            dense=latency([r[0] for r in rows]),
            compact=latency([r[1] for r in rows]),
            exact=pct([r[2] for r in rows]),
        )
    forecasts["F10"] = dict(
        value=times["384"]["dense"]["median_us"] / times["24"]["dense"]["median_us"],
        n=len(runs) * len(runs[0]["times"]["24"]),
    )
    values = {k: v["value"] for k, v in forecasts.items()}
    scale = {}
    for n in DIMS:
        rows = [r for x in runs for r in x["combo"][str(n)]]
        scale[str(n)] = dict(
            n=len(rows),
            verified=pct([r["success"] for r in rows]),
            common=pct([r["success"] for r in rows if r["common"]]),
            familiar=pct([r["familiar"] for r in rows]),
            flat=pct([r["flat"] == r["g"] for r in rows]),
            role=pct([r["role"] == r["g"] for r in rows]),
            answers=pct([r["answer"] for r in rows]),
            bilinear=pct([r["direct"] for r in rows if "direct" in r]),
        )
    budgets = {}
    material = [r for run in mat for r in run]
    for method in ("raw", "structured", "random"):
        budgets[method] = [
            dict(
                k=k,
                complete=pct([r["stats"][method][i][0] for r in material]),
                precision=pct([r["stats"][method][i][1] / k for r in material]),
            )
            for i, k in enumerate(BUDGET)
        ]
    avoid = block(mat, lambda r: int(r["immediate"]) - int(r["wrong"]))
    equivalent = block(eq, lambda r: r["served"])
    actions = {
        kind: {
            a: sum(r["action"] == a for run in subset(kind) for r in run)
            for a in ("abstain", "preview", "clarify")
        }
        for kind in ("hold", "material", "equivalent")
    }
    decisions = [
        values["F02"] >= 5,
        values["F04"] >= 5,
        avoid["value"] >= 10 and equivalent["value"] >= 90 and values["F06"] == 0,
        values["F08"] >= 5,
        values["F10"] < 16
        and min(scale[k]["common"] for k in ("24", "384")) >= 80
        and values["F09"] <= 5,
    ]
    costs = {
        k: latency([r["ns"][j] for x in runs for r in x[group]])
        for k, group, j in [
            ("routes", "blind", 0),
            ("solve_and_check", "blind", 1),
            ("discovery", "ambiguity", 0),
            ("consequence", "ambiguity", 1),
        ]
    }
    return dict(
        values=values,
        clarification=dict(
            material=len(material),
            chosen_axis=pct(
                [r["axis_ok"] for r in material if r["action"] == "clarify"]
            ),
            reply_given_question=pct(
                [r["reply"] for r in material if r["action"] == "clarify"]
            ),
            top_one_member=pct([r["first"] for r in material]),
            exhaustive_recall=pct([r["exhaustive"] for r in material]),
        ),
        forecasts=forecasts,
        decisions=decisions,
        scale=scale,
        timing=times,
        costs=costs,
        budgets=budgets,
        actions=actions,
        immediate_reduction=avoid,
        equivalent=equivalent,
        routes={
            k: pct([get(r, k) for run in blind for r in run])
            for k in blind[0][0]["metrics"]
        },
    )
