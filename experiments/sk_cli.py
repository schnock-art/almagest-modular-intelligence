"""Aggregate lineage-level replay."""

import json, re
from statistics import median
from sk_trial import MODES, CHAINS, records
from sk_population import review as population
import numpy as np


def review(n):
    key, rs = records(n)
    s = np.random.default_rng(7300000)

    def ci(values):
        a = np.array(values, dtype=float).reshape(4, 24)
        draws = sum(g[s.integers(24, size=(10000, 24))].mean(axis=1) for g in a) / 4
        return [float(a.mean()), *np.quantile(draws, [0.00625, 0.99375]).tolist()]

    def total(v):
        return np.sum(v, axis=0).tolist()

    offers = {
        k: {
            j: sum(r["panel"][k][j] for r in rs)
            for j in ("accepted", "intact", "typed", "attributed", "rich", "challenge")
        }
        for k in rs[0]["panel"]
    }
    stats = {}
    for mode in MODES:
        a = [r["school"][mode] for r in rs]
        stats[mode] = dict(
            answers=total([v["research"] for v in a]),
            operational=sum(v["operational"] for v in a),
            accepted=sum(v["admitted"] for v in a),
            examples=sum(len(v["pairs"]) for v in a),
            labels=sum(v["inspected"] for v in a),
            volume=sum(v["bytes"] for v in a),
            ns=np.median([v["ns"] for v in a], axis=0).tolist(),
        )
        if "identification" in a[0]:
            stats[mode]["identified"] = total([v["identification"] for v in a])
    chains = {}
    for m in CHAINS:
        chains[m] = {}
        for k in (1, 2, 4, 8, 16):
            chains[m][k] = []
            for j in (0, 1):
                ys = [v["chains"][m][k - 1][j] for v in rs]
                chains[m][k].append(
                    [
                        sum(y["fit"][1] for y in ys),
                        sum(y["exact"] for y in ys),
                        sum(y["valid"] for y in ys),
                        sum(y["payload"] for y in ys),
                    ]
                )
    costs = [r["cost"] for r in rs]
    return dict(
        key=key,
        panel=offers,
        school=stats,
        chains=chains,
        F01=sum(r["life"]["correct"] == 32 for r in rs),
        F02=ci([1 - int(r["panel"]["opposite"]["accepted"]) for r in rs]),
        F03=offers["biased"]["accepted"],
        F04=[
            sum(v["intact"] for v in offers.values()),
            sum(96 - v["accepted"] for v in offers.values()),
        ],
        F05=[sum(r["life"][k] for r in rs) for k in ("violations", "denials")],
        F06=ci(
            [
                (
                    r["school"]["contrast"]["research"][1]
                    - r["school"]["positive"]["research"][1]
                )
                / 32
                for r in rs
            ]
        ),
        F07=ci(
            [
                r["school"]["random"]["identification"][0]
                - r["school"]["student"]["identification"][0]
                for r in rs
            ]
        ),
        F08=ci(
            [
                (r["school"]["student"]["operational"] - r["life"]["correct"]) / 32
                for r in rs
            ]
        ),
        F09=sum(r["life"]["regressions"] for r in rs),
        F10={
            m: [chains[m][1][j][0] - chains[m][8][j][0] for j in (0, 1)] for m in CHAINS
        },
        F12=[median(v[k] for v in costs) for k in ("minimal", "rich")]
        + [
            median(v["rich"] - v["minimal"] for v in costs),
            median(v["rich"] / v["minimal"] - 1 for v in costs),
        ],
        lookup=total([r["school"]["lookup"] for r in rs]),
        nearest=sum(r["school"]["nearest"] for r in rs),
    )


def main(command, args):
    if not __debug__:
        raise SystemExit("assertions required")
    op = args[0] if args else "trace"
    if op in ("run", "review", "population"):
        if len(args) > 2 or (
            len(args) == 2 and not re.fullmatch("[1-9][0-9]{0,4}", args[1])
        ):
            raise SystemExit("positive run number")
        n = int(args[1]) if len(args) > 1 else 1
        result = (
            review(n)
            if op == "review"
            else population(n)
            if op == "population"
            else dict(key=records(n, True)[0])
        )
    else:
        if len(args) > 1:
            raise SystemExit("unexpected arguments")
        from sk_demo import demo

        result = demo(command, op)
    print(json.dumps(result, allow_nan=False))
