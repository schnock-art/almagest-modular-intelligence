# SPDX-License-Identifier: MPL-2.0
"""Recount by signed coordinate, without model ranking or L1 relation tables."""

from iris_world import check, worlds


def value(g, d):
    op, t, a, r, h = g
    objects = d["objects"]
    (ref,) = [
        o for o in objects if o["color"] == ("green", "yellow", "brown", "gray")[a]
    ]
    eligible = [
        o
        for o in objects
        if o["color"] == ("red", "blue", "purple", "cyan")[t]
        and (h == 0 or o["shape"] == "cube")
    ]
    n = sum(
        (o["x"] < ref["x"], o["x"] > ref["x"], o["y"] > ref["y"], o["y"] < ref["y"])[r]
        for o in eligible
    )
    return [str(n), "yes" if n else "no", "no" if n else "yes"][op]


def verify_run(p, run):
    for row, result in zip(p["blind"], run["blind"], strict=True):
        pred = result["pred"]
        g = row["g"]
        check(
            pred["role"][3]
            == (
                pred["literal"][3]
                + (1 if pred["literal"][3] % 2 == 0 else -1) * pred["reverse"]
            ),
            "perspective",
        )
        docs = worlds(row["key"])
        check(
            [value(pred["role"], d) for d in docs] == result["answers"], "blind answers"
        )
        for a in ("role", "slot", "flat", "rule", "literal"):
            check(result["metrics"][a] == int(pred[a] == g), "blind metric")
    for row, result in zip(p["ambiguity"], run["ambiguity"], strict=True):
        required = row["gold"]
        if not required:
            check(result["kind"] == "hold", "incompatible")
            continue
        docs = worlds(row["key"])[: 1 if row["purpose"] == "now" else 2]
        expected = {tuple(value(g, d) for d in docs) for g in required}
        check(
            result["kind"] == ("material" if len(expected) > 1 else "equivalent"),
            "purpose",
        )
        check(
            result["stats"]["structured"][2][0]
            == all(g in result["ranked"] for g in required),
            "recall",
        )
    for rows in run["combo"].values():
        for row in rows:
            check(
                sum(row["g"]) % 4 == 0 and row["success"] == (row["slot"] == row["g"]),
                "composition",
            )
