# SPDX-License-Identifier: MPL-2.0
"""Finite accessible interventions. The selector sees only the catalogue and receipts."""

from random import Random
from math import log2
from time import perf_counter_ns

RANK = "first random shuffle length predicates support prior tree".split()
SINGLE = "random cover mutate boundary sequence split tree purpose".split()
PORT = "dispatch mixture cycle history adaptive".split()
STOP = "fixed first unique goal confidence gain value economic exhausted".split()


def landscape(seed, d, wide):
    r = Random(seed)
    width = r.choice([12, 18, 30] if wide else [10, 14])
    # Four public feature maps on decimal vectors. Include a shortcut and a copy.
    xs = []
    for i in range(128):
        a = [r.randrange(10) for _ in range(width)]
        a[-1] = a[0]
        if i % 5:
            a[-2] = a[1]
        if d == 0:
            z = a
        elif d == 1:
            z = [(x - y) % 10 for x, y in zip(a, a[1:] + a[:1])]
        elif d == 2:
            z = [sum(a[: j + 1]) % 10 for j in range(width)]
        else:
            z = [min(9, x * y // 5) for x, y in zip(a, a[::-1])]
        xs.append(z)
    rules = []
    for _ in range(r.choice([3, 8, 16])):
        for k in range(1, 11):
            cols = r.sample(range(width), min(k, 6))
            anchor = r.choice(xs)

            def fires(x):
                v = [x[c] for c in cols]
                w = [anchor[c] for c in cols]
                if k <= 6:
                    return all((a >= 5) == (b >= 5) for a, b in zip(v, w))
                if k == 7:
                    return v[0] == w[0]
                if k == 8:
                    return all(
                        (a < b) == (c < e)
                        for a, b, c, e in zip(v, v[1:] + v[:1], w, w[1:] + w[:1])
                    )
                if k == 9:
                    return sorted(range(4), key=v.__getitem__) == sorted(
                        range(4), key=w.__getitem__
                    )
                return v[0] == w[0] and (v[1] >= 5 or v[2] == w[2])

            mask = sum(int(fires(x)) << i for i, x in enumerate(xs))
            if mask:
                rules.append((mask, k, cols))
    r.shuffle(rules)
    return xs, rules


def bit(h, i):
    return (h >> i) & 1


def tree(xs, hist):
    # Greedy binary CART on observed threshold features.
    def grow(ids, cols):
        yes = sum(hist[i] for i in ids)
        if not cols or yes in (0, len(ids)):
            return lambda x: int(2 * yes >= len(ids))

        def impurity(group):
            n = sum(hist[i] for i in group)
            return n * (len(group) - n) / max(1, len(group))

        def split(c):
            return {i for i in ids if xs[i][c] < 5}

        c = min(cols, key=lambda j: impurity(split(j)) + impurity(ids - split(j)))
        left = split(c)
        if not left or left == ids:
            return lambda x: int(2 * yes >= len(ids))
        a, b = grow(left, cols - {c}), grow(ids - left, cols - {c})
        return lambda x: (a if x[c] < 5 else b)(x)

    f = grow(set(hist), set(range(len(xs[0]))))
    return sum(f(x) << i for i, x in enumerate(xs))


def rank(method, rules, xs, hist, r):
    if method == "tree":
        return tree(xs, hist)
    pool = list(rules)
    if method == "shuffle":
        r.shuffle(pool)
    if method == "random":
        return r.choice(pool)[0]
    if method in ("first", "shuffle"):
        return pool[0][0]

    def score(row):
        h, k, c = row
        length = len(c) + sum(j.bit_length() for j in c)
        return {
            "length": length,
            "predicates": len(c),
            "support": -h.bit_count(),
            "prior": length + log2(h.bit_count()),
        }[method]

    return min(pool, key=score)[0]


def choose(method, pool, xs, hist, options, goal, r, t):
    masks = [h for h, _, _ in pool]
    n = len(masks)
    if method in ("split", "gain", "priced", "purpose", "look", "exhaustive"):

        def merit(i):
            a = sum(bit(h, i) for h in masks)
            b = n - a
            if method == "gain":
                return -sum(x * log2(x / n) for x in (a, b) if x)
            if method == "priced":
                return a * b / (1 + i % 4)
            if method == "purpose":
                return (i == goal and a * b > 0, a * b)
            if method == "look":

                def residual(group):
                    return min(
                        sum(sum(bit(h, j) == y for h in group) ** 2 for y in (0, 1))
                        for j in options[:8]
                    )

                return -sum(
                    residual([h for h in masks if bit(h, i) == y]) for y in (0, 1)
                )
            if method == "exhaustive":
                return a * b > 0
            return a * b

        return max(options, key=merit), n * len(options) * (
            16 if method == "look" else 1
        )
    if method == "random" or not hist:
        return r.choice(options), 1
    if method == "sequence":
        return options[0], 1
    if method == "tree":
        model = tree(xs, hist)
        return max(options, key=lambda i: bit(model, i)), len(xs) * len(xs[0]) * len(
            hist
        )
    last = xs[next(reversed(hist))]
    c = t % len(last)

    def quality(i):
        x = xs[i]
        if method == "boundary":
            return -abs(x[c] - 4.5)
        if method == "cover":
            return sum((x[c] >= 5, x[j] >= 5) not in seen[j] for j in range(len(x)))
        return -sum(a != b for a, b in zip(x, last))

    if method == "cover":
        seen = [
            {(xs[i][c] >= 5, xs[i][j] >= 5) for i in hist} for j in range(len(last))
        ]
    return max(options, key=quality), len(last) * (len(options) + len(hist))


def trial(seed, xs, rules, read, method, initial, goal, budget, stop="fixed", cap=None):
    r = Random(seed)
    hist = dict(initial)
    pool = list(rules)
    for i, y in hist.items():
        pool = [row for row in pool if bit(row[0], i) == y]
    work = 0
    rewards = dict.fromkeys(SINGLE, 0)
    counts = dict.fromkeys(SINGLE, 0)
    while len(hist) < budget:
        options = [i for i in range(112) if i not in hist]
        t, n = len(hist), len(pool)
        votes = sum(bit(h, goal) for h, _, _ in pool)
        risk = min(votes, n - votes) / n
        union, common = 0, (1 << 128) - 1
        for h, _, _ in pool:
            union |= h
            common &= h
        if cap and work + n * 3 + 112 + 24 > cap:
            break
        work += n * 3 + 112
        if (
            stop == "first"
            or stop == "unique"
            and n == 1
            or stop == "goal"
            and risk == 0
            or stop == "confidence"
            and risk <= 0.1
            or stop == "exhausted"
            and not (union ^ common) & ((1 << 112) - 1)
            or stop == "value"
            and risk * (10 if goal % 2 else 1) < 0.4
            or stop == "economic"
            and risk * 10 < 1 + t / 4
        ):
            break
        arm = method
        if method in PORT:
            work += len(SINGLE) * 3
            if method == "cycle":
                arm = SINGLE[t % len(SINGLE)]
            elif method == "mixture":
                arm = r.choice(SINGLE)
            elif method == "dispatch":
                arm = "split" if any(hist.values()) else "cover"
            elif method == "history":
                arm = max(SINGLE, key=lambda a: (1 + rewards[a]) / (1 + counts[a]))
            else:
                arm = (
                    "split"
                    if any(hist.values())
                    else max(
                        SINGLE, key=lambda a: (1 + rewards[a]) / (1 + counts[a]) ** 0.5
                    )
                )
        if cap:
            charge = {
                "split": n * len(options),
                "purpose": n * len(options),
                "tree": len(xs) * len(xs[0]) * t if hist else 1,
                "cover": len(xs[0]) * (len(options) + t) if hist else 1,
                "mutate": len(xs[0]) * (len(options) + t) if hist else 1,
                "boundary": len(xs[0]) * (len(options) + t) if hist else 1,
            }.get(arm, 1)
            if work + charge + n > cap:
                break
        i, cost = choose(arm, pool, xs, hist, options, goal, r, t)
        work += cost + n
        if (
            stop == "gain"
            and min(sum(bit(h, i) == y for h, _, _ in pool) for y in (0, 1)) / n < 0.05
        ):
            break
        if cap and work > cap:
            break
        hist[i] = read(i)
        pool = [row for row in pool if bit(row[0], i) == hist[i]]
        if method in PORT:
            counts[arm] += 1
            rewards[arm] += (n - len(pool)) / n
    return pool[0][0], hist, len(pool), work


def search(seed, d, wide):
    xs, rules = landscape(seed, d, wide)
    r = Random(seed + 5)
    target, k, _ = r.choice(rules)

    def read(i):
        return bit(target, i)

    pos = r.choice([i for i in range(128) if read(i)])
    initial = {pos: 1, **{i: 0 for i in range(4) if not read(i)}}
    pool = [
        row for row in rules if all(bit(row[0], i) == v for i, v in initial.items())
    ]
    goal = r.choice([i for i in range(128) if i not in initial])
    out = {
        "order": k,
        "width": len(xs[0]),
        "candidates": len(pool),
        "classes": len(set(h for h, _, _ in pool)),
    }
    for m in RANK:
        out["rank." + m] = int(rank(m, pool, xs, initial, r) == target)

    def run(label, m, init, b, stop="fixed", cap=None):
        start = perf_counter_ns()
        h, hist, n, work = trial(seed, xs, rules, read, m, init, goal, b, stop, cap)
        ns = perf_counter_ns() - start
        hit = int(any(hist.values()))
        if not all(bit(h, i) == y for i, y in hist.items()):
            raise ValueError("inconsistent hypothesis")
        if not all(bit(h, i) == read(i) for i in range(128)) == (h == target):
            raise ValueError("verification drift")
        ok = int(h == target and hit)
        service = int(bit(h, goal) == read(goal))
        future = (h ^ target).bit_count()
        # Offline cost of continuing after agreement on the requested consequence.
        extra = 0
        if label.startswith("stop."):
            survivors = [row[0] for row in pool]
            for i, y in list(hist.items())[len(init) :]:
                extra += int(len({bit(v, goal) for v in survivors}) == 1)
                survivors = [v for v in survivors if bit(v, i) == y]
            if len(survivors) != n:
                raise ValueError("count drift")
        out.update(
            {
                label + "." + key: value
                for key, value in dict(
                    ok=ok,
                    hit=hit,
                    service=service,
                    future=future,
                    extra=extra,
                    calls=len(hist),
                    remaining=n,
                    work=work,
                    ns=ns,
                    lifetime=len(hist)
                    + future
                    + (1 - service) * (10 if goal % 2 else 1),
                ).items()
            }
        )
        return ok

    for m in ("split", "gain", "priced", "purpose", "look", "exhaustive"):
        run("direct." + m, m, initial, len(initial) + 6)
    for s in STOP:
        run("stop." + s, "split", initial, len(initial) + 12, s)
    for mode, cap in (("mixed", None), ("limited", 30000)):
        budget = r.choice([8, 16, 32])
        methods = SINGLE + PORT
        r.shuffle(methods)
        scores = [run(mode + "." + m, m, {}, budget, cap=cap) for m in methods]
        out[mode + ".oracle"] = max(scores)
    return out
