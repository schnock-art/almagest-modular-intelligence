# SPDX-License-Identifier: MPL-2.0
"""Independent scalar checks for saved research records."""

from lg4 import require


def draws(seed):
    mask = (1 << 64) - 1
    while True:
        seed = (seed + 0x9E3779B97F4A7C15) & mask
        z = seed
        for shift, m in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)):
            z = ((z ^ (z >> shift)) * m) & mask
        yield z ^ (z >> 31)


def cause(j):
    n, p = j["n"], j["p"]
    seq = draws(j["seed"] ^ 938111)
    cols = list(range(3, n))
    for a in range(3):
        b = a + next(seq) % (len(cols) - a)
        cols[a], cols[b] = cols[b], cols[a]
    i, k, h = cols[:3]
    if p in (5, 10):
        i = 3 + next(seq) % (n - 5)
    if p >= 13:
        i = 3 + next(seq) % (n - 6)
    a, b, c = [next(seq) % 10 for _ in range(3)]

    def test(x):
        if p in (0, 7):
            return False
        if p == 8:
            raise ValueError("stochastic")
        if p == 1:
            return x[i] == 9
        if p == 2:
            return (x[i], x[k]) == (a, b)
        if p == 3:
            return (x[i], x[k], x[h]) == (a, b, c)
        if p == 4:
            return x[i] + x[k] == 17
        if p == 9:
            return x[i] == x[k]
        if p in (13, 14) and x[i] != x[i + 3]:
            return False
        if p in (5, 13):
            return min(x[i : i + 3]) >= 6
        if p in (10, 14):
            return max(x[i], x[i + 2]) <= 2 and x[i + 1] > 6
        return x[i] == a

    return test


def value(d, x, hit):
    a, b, c = x[:3]
    if d == 0:
        return (a + 1 + hit) ** 2 + (b + 1) ** 2 + (c + 1) ** 2
    if d == 1:
        return -1 if hit else next((i for i, v in enumerate(x[:3]) if v < 2), 3)
    if d == 2:
        return min(a, b + c) + hit * (c + 1)
    y = max(0, a + b - c)
    return -1 - y if hit else y


def fires(rule, x):
    if rule is None:
        return False
    kind, data = next(iter(rule.items()))
    if kind == "All":
        return all(x[i] == v for i, v in data)
    if kind == "Sum":
        return sum(x[i] for i in data) == 17
    if kind == "Equal":
        return x[data[0]] == x[data[1]]
    if kind == "Linked":
        i, seq = data
        return x[i] == x[i + 3] and fires({"Sequence" if seq else "Cycle": i}, x)
    if kind == "Cycle":
        return min(x[data : data + 3]) >= 6
    require(kind == "Sequence")
    return x[data] < 3 and x[data + 1] >= 7 and x[data + 2] < 3


def audit(j, r):
    ledger = r["ledger"]
    n = ledger["observed"]
    require(n <= j["budget"] and sum(ledger["mode"]) == n and ledger["proposals"] >= n)
    require(
        ledger["checks"] == 16
        and ledger["served"] == 32
        and 0 <= r["validation"] <= 16
        and 0 <= r["correct"] <= 32
    )
    require(
        r["recovered"]
        == bool(
            j["p"] not in (0, 7, 8)
            and r["encounter"]
            and r["rule"]
            and r["validation"] == 16
            and r["correct"] == 32
        )
    )
    require(0 <= r["encounter"] <= n and 0 <= r["recognized"] <= n)
    if j["source"] == "sensor":
        require(r["encounter"] == r["recognized"])
    if j["source"] in ("shared", "self"):
        require(r["internal"] == n and not r["rule"])
    if j["p"] == 0:
        require(not r["encounter"])
    if j["policy"].startswith("forecast-") and j["policy"][9:] not in (
        "analytic",
        "none",
        "simulation",
        "stump",
    ):
        require(ledger["errors"] == 64 and ledger["forecasts"] == 1280)
    if not j["trace"]:
        return
    require(len(r["steps"]) == n and len(r["witnesses"]) == 48)
    d = j["d"]
    test = cause(j)
    scores = []
    for index, s in enumerate(r["steps"] + r["witnesses"]):
        x = s["x"]
        require(len(x) == j["n"] and all(0 <= v <= 9 for v in x))
        if j["p"] != 8:
            require(s["independent"] == value(d, x, test(x)))
        if j["source"] == "sensor":
            require(s["independent"] == s["reported"])
        expect = value(d, x, index >= n and fires(r["rule"], x))
        require(expect == s["predicted"])
        if index >= n:
            scores.append(expect == s["independent"])
    require(sum(scores[:16]) == r["validation"] and sum(scores[16:]) == r["correct"])
    require(
        r["encounter"]
        == next(
            (
                i
                for i, s in enumerate(r["steps"], 1)
                if s["predicted"] != s["independent"]
            ),
            0,
        )
    )
