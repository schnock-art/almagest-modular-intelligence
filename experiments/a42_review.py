"""A4.2 preregistered contrasts. Resample complete blocks, never candidates."""

from a42_study import path, pin, read, ARMS, FAMILIES
from collections import Counter
from statistics import median
import numpy as np


def good(row, arm):
    return row["first"].get(arm) in row["valid"]


def solved(x):
    return (
        bool(x["maps"]) and x["complete"] and not x["cut"] and x["answer"] == x["truth"]
    )


def summarize(libs):
    return dict(
        n=len(libs),
        available=sum(bool(x["valid"]) for x in libs),
        slots=len(libs) * 12,
        work=sum((Counter(x["work"]) for x in libs), Counter()),
        retrieval_ns=median(x["ns"] for x in libs),
        arms={
            a: dict(
                picks=sum(a in x["first"] for x in libs),
                valid=sum(good(x, a) for x in libs),
                executed=sum(a in x["outcomes"] for x in libs),
                correct=sum(x["outcomes"].get(a) == x["truth"] for x in libs),
                no_source_declines=sum(
                    not x["valid"] and a not in x["first"] for x in libs
                ),
            )
            for a in ARMS
        },
    )


def blocks(n):
    key = pin()
    return [read(path(n, b), key + str(b)) for b in range(48)]


def review(n):
    raw = blocks(n)
    rows = [x for u in raw for x in u["rows"]]
    idx = np.random.default_rng(980000).integers(48, size=(10000, 48))

    def ci(f, fn=np.mean):
        v = np.array([f(x) for x in rows], dtype=float).reshape(-1, 2)
        return [float(fn(v)), *np.quantile(fn(v[idx], axis=(1, 2)), [0.00625, 0.99375])]

    def pair(x, protected):
        score = 0
        for g, y in x["trap"].items():
            v = y["guarded" if protected else "raw"]
            score += int(
                (g == "near" and v == y["truth"]) or (g == "spread" and v is None)
            )
        return score / 2

    ms = [x["tricky"] for x in rows]
    wake = [v for x in rows for v in x["wake"]]
    cases = {k: sum(solved(x["cases"][k]) for x in rows) for k in ("partial", "exact")}
    return dict(
        key=pin(),
        n=len(rows),
        wall_ns=sum(b["ns"] for b in raw),
        primary=dict(
            F01=ci(lambda x: solved(x["cases"]["exact"])),
            F02=ci(
                lambda x: (
                    int(good(x["tricky"], "goal")) - int(good(x["tricky"], "typed"))
                )
            ),
            F03=ci(lambda x: pair(x, True) - pair(x, False)),
            F10=ci(lambda x: x["timing"]["fresh"] / x["timing"]["new"], np.median),
        ),
        cases=cases,
        F06=cases["partial"] / cases["exact"] if cases["exact"] else None,
        multiple=sum(len(x["cases"]["exact"]["maps"]) > 1 for x in rows),
        trap={
            g: {
                a: dict(
                    accepted=sum(x["trap"][g][a] is not None for x in rows),
                    correct=sum(x["trap"][g][a] == x["trap"][g]["truth"] for x in rows),
                )
                for a in ["raw", "guarded"]
            }
            for g in ("near", "spread")
        },
        misleading=summarize(ms),
        F09=dict(
            disagree=sum(x["ranks"]["minimum"] != x["ranks"]["product"] for x in rows),
            **{
                m: sum(x["ranks"][m] in x["cases"]["partial"]["maps"] for x in rows)
                for m in ("minimum", "product")
            },
        ),
        F11=ci(lambda x: 1 - x["timing"]["hit"] / x["timing"]["fresh"], np.median),
        stages={k: median(x["timing"][k] for x in rows) for k in rows[0]["timing"]},
        wake=summarize(wake),
        sources=Counter(
            y["origins"][y["first"]["goal"]] + "->" + FAMILIES[j]
            for b in raw
            for j, x in enumerate(b["rows"])
            for y in x["wake"]
            if good(y, "goal")
        ),
        by_mode={
            mode: [
                sum(bool(x["wake"][i]["valid"]) for x in rows),
                sum(good(x["wake"][i], "goal") for x in rows),
            ]
            for i, mode in enumerate(["near", "spread", "strict"])
        },
    )
