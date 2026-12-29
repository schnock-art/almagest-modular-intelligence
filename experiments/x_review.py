# SPDX-License-Identifier: MPL-2.0
"""Paired block summaries. All times are ns."""

from collections import Counter
import numpy as np

FAMILIES = ("measure", "drift", "lesson")


def review(rows, stable):
    ix = np.random.default_rng(8801).integers(0, len(rows), (10000, len(rows)))

    def ci(array, primary=False, fn=lambda v: v):
        a = np.array(array, float)
        q = 0.025 / (3 if primary else 1)
        draws = fn(a[ix].mean(axis=1))
        return [
            round(float(x), 6)
            for x in (fn(a.mean(axis=0)), *np.quantile(draws, [q, 1 - q]))
        ]

    def paired(f, p=False):
        return ci([f(r) for r in rows], p)

    def overall(r, k):
        return sum(r[j][k]["success"] for j in FAMILIES) / 3

    def released(v):
        return v["status"] == "delivered"

    def repeated(r):
        return [
            sum(x[k] for x in r[arm])
            for arm in ("fresh", "retained")
            for k in ("wall", "success")
        ]

    forecast = dict(
        F01=paired(lambda r: overall(r, "authored")),
        F02=paired(lambda r: overall(r, "typed") - overall(r, "authored")),
        F03=paired(lambda r: overall(r, "words") - overall(r, "typed")),
        F04=paired(lambda r: r["drift"]["typed"]["success"]),
        F05=paired(lambda r: sum(x["status"] == y for y, x in r["faults"][:4]) / 4),
        F06=paired(
            lambda r: r["lesson"]["typed"]["success"] - r["lesson"]["none"]["success"],
            True,
        ),
        F07=paired(lambda r: r["miss"][0] - r["miss"][1], True),
        F08=paired(
            lambda r: r["drift"]["all"]["probes"] - r["drift"]["typed"]["probes"], True
        ),
        F09=paired(lambda r: released(r["faults"][4][1])),
        F10=paired(
            lambda r: sum(released(x) for y, x in r["faults"] if y == "authority") / 3
        ),
        F11_ns=paired(
            lambda r: r["measure"]["typed"]["wall"] - r["measure"]["authored"]["wall"]
        ),
        F11_ratio=ci(
            [[r["measure"][k]["wall"] for k in ("typed", "authored")] for r in rows],
            fn=lambda x: x[..., 0] / x[..., 1],
        ),
        F12=ci(
            [repeated(r) for r in rows],
            fn=lambda x: 1 - x[..., 2] * x[..., 1] / (x[..., 0] * x[..., 3]),
        ),
    )

    def stats(xs):
        totals = Counter()
        for x in xs:
            totals.update(x["stages"])
        return dict(
            n=len(xs),
            statuses=Counter(x["status"] for x in xs),
            stages=totals,
            **{
                k: sum(x.get(k, 0) for x in xs)
                for k in ("wall", "cpu", "success", "questions", "probes")
            },
        )

    by = {j: {k: stats([r[j][k] for r in rows]) for k in rows[0][j]} for j in FAMILIES}
    for arm in ("fresh", "retained"):
        by[arm] = stats([x for r in rows for x in r[arm]])
    by["low"] = stats([r["low"] for r in rows])
    return dict(
        forecast=forecast,
        arms=by,
        stable=sum(r[j]["typed"]["success"] for j in FAMILIES for r in stable),
        confusion=[
            Counter(
                r["faults"][i][0] + "->" + r["faults"][i][1]["status"] for r in rows
            )
            for i in range(9)
        ],
        misses=np.sum([r["miss"] for r in rows], axis=0).tolist(),
        ports=np.sum([r["ports"] for r in rows], axis=0).tolist(),
        teaching={
            k: np.sum([r["teaching"][k] for r in rows], axis=0).tolist()
            for k in rows[0]["teaching"]
        },
    )
