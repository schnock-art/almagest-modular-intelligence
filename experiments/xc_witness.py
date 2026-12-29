# SPDX-License-Identifier: MPL-2.0
"""Additional passive evidence. No persistent grants or inference from a vote."""

from xc_evidence import D, assess


def recover(t, base, order, read, distinct, histogram, mode, price):
    checks = []

    def ask(x):
        assert x in D and x != t and x not in dict(checks)
        checks.append((x, read(x)))
        return checks[-1][1]

    log = assess(t, base, ask, "adequacy", order)
    predicted = log["answer"]
    if mode == "original" or (
        mode in ("conditional", "priced") and predicted is not None
    ):
        return predicted, False, checks, "four-probe policy"
    for x in order:
        if x not in dict(checks):
            ask(x)
    count = None if mode == "permutation" else distinct()
    consult = count is not None and (mode != "priced" or count < 8 or price < 2)
    tally = list(histogram()) if consult else [1] * 8
    if (
        len(tally) != 8
        or any(type(k) != int or k < 0 for k in tally)
        or sum(tally) != 8
        or (count is not None and sum(k > 0 for k in tally) != count)
    ):
        return None, consult, checks, "inconsistent counts"
    for _, y in checks:
        tally[y] -= 1
    if min(tally) < 0 or tally.count(1) != 1:
        return None, consult, checks, "no unique remainder"
    return tally.index(1), consult, checks, "remaining occupancy"
