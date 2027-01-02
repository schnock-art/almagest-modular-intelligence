# SPDX-License-Identifier: MPL-2.0
"""Independent arithmetic checks. No reader, model or generator imports."""

from statistics import mean


def verify(x, choices):
    if x["F03"] != 100 * (x["structured"] - x["isolated"]):
        raise ValueError("context")
    if x["H1"] != x["typed"] - x[choices["context"]]:
        raise ValueError("contrast")
    if x["hybrid"] != x[choices["reader"] + ".service"]:
        raise ValueError("hybrid")
    if x["F05"] != 1 - mean(
        x[k + ".wrong"] for k in ("binding", "filtered", "scope", "negation", "open")
    ):
        raise ValueError("omissions")
    if x["invisible_valid.accept"] != x["invisible_missing.accept"]:
        raise ValueError("hidden signal")
    for name in (
        "fixed",
        "random",
        "split",
        "gain",
        "immediate",
        "task",
        "priced",
        "never",
        "short",
        "dp",
        "budget",
    ):
        counts = []
        for k in (0, 1, 2, 3, 4, 8):
            p = f"{name}.{k}."
            if x[p + "exact"] > x[p + "task"]:
                raise ValueError("goal")
            if x[p + "questions"] == 0 and x[p + "remaining"] != x["never.0.remaining"]:
                raise ValueError("changed without observation")
            counts.append(x[p + "exact"])
        if sum(counts) / 6 != x[name]:
            raise ValueError("budget")
    for k, v in x.items():
        if (
            k.endswith(".service")
            and k[:-8] + ".wrong" in x
            and v + x[k[:-8] + ".wrong"] > 1.000001
        ):
            raise ValueError("commitment")
