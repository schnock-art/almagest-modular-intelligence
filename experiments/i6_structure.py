# SPDX-License-Identifier: MPL-2.0
"""Descriptive transfer check. Outputs and revisions are quantitative."""

import random
from collections import deque
from lg4 import require


def observe(d, k, x):
    # Area of the union of two petal beds with a hidden horizontal offset.
    if d == 0:
        beds = [(0, 0, x[0]), (x[1] + k, x[2], x[3])]
        return len(
            {(a + u, b + v) for a, b, w in beds for u in range(w) for v in range(w)}
        )
    if d == 1:
        # Travel through a directed chain with an optional bypass.
        queue = deque([(0, 0)])
        visited = set()
        while queue:
            node, depth = queue.popleft()
            if node == 12:
                return depth
            if node in visited:
                continue
            visited.add(node)
            queue.append((node + 1, depth + 1))
            if node == k and x[node] >= 5:
                queue.append((min(12, node + x[node]), depth + 1))
        raise ValueError("chain")
    if d == 2:
        # Meter clips each converted burst separately.
        return sum(sum(1 for tick in range(a * 3) if tick < k + 12) for a in x)
    # Pulse train through a refractory gate.
    next_free = 0
    count = 0
    for i, v in enumerate(x):
        if v >= 6 and i >= next_free:
            next_free = i + k + 1
            count += 1
    return count


def model(d, k, x):
    if d == 0:
        w, a, b, v = x[:4]
        return w * w + v * v - min(v, max(0, w - a - k)) * min(v, max(0, w - b))
    if d == 1:
        return 12 if x[k] < 5 else k + 1 + max(0, 12 - k - x[k])
    if d == 2:
        return 3 * sum(x) - sum(max(0, 3 * a - 12 - k) for a in x)
    pending = [i for i, v in enumerate(x) if v >= 6]
    count = 0
    while pending:
        count += 1
        pending = [i for i in pending if i > pending[0] + k]
    return count


def choose(d, options, candidates, directed):
    if not directed:
        return candidates[0]
    if len(options) == 1:
        # Exercise high load in the absence of disagreement.
        return max(candidates, key=sum)
    return max(candidates, key=lambda x: len({model(d, k, x) for k in options}))


def experiment(seed, d, directed):
    r = random.Random(seed)
    secret = random.Random(seed + 71).randrange(1, 10)
    prior = (10, 11, 18, 0)[d]
    options = [prior]
    evidence = []
    first = 0
    for i in range(16):
        pool = [[r.randrange(10) for _ in range(12)] for _ in range(8)]
        x = choose(d, options, pool, directed)
        y = observe(d, secret, x)
        evidence.append([x, y])
        if not first and model(d, prior, x) != y:
            first = i + 1
            options = list(range(1, 10))
        options = [k for k in options if all(model(d, k, z) == v for z, v in evidence)]
        require(options, "structural grammar lost truth")
    check = random.Random(seed + 92)
    fresh = [[check.randrange(10) for _ in range(12)] for _ in range(32)]
    passed = sum(model(d, options[0], x) == observe(d, secret, x) for x in fresh)
    return dict(
        first=first,
        remaining=options,
        passed=passed,
        verified=bool(first and passed == 32),
        evidence=evidence,
    )


def supplement(seed):
    return {
        f"{d}/{m}": experiment(seed * 100 + 90 + d, d, m == "directed")
        for d in range(4)
        for m in ["random", "directed"]
    }
