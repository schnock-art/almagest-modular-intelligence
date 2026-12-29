# SPDX-License-Identifier: MPL-2.0
"""Choice on finite public contracts. No world, seed, family, clock or referee."""

from itertools import combinations
from collections import Counter

D = tuple(range(8))


def exchange(i, j):
    a = list(D)
    a[i], a[j] = a[j], a[i]
    return tuple(a)


def vocabulary():
    transforms = [tuple((s * x + b) % 8 for x in D) for s in (1, -1) for b in D]
    transforms.extend(tuple(x ^ b for x in D) for b in D)
    transforms.extend(exchange(i, j) for i, j in combinations(D, 2))
    return tuple(dict.fromkeys(transforms))


SPACE = vocabulary()


def question(models, available, target):
    # Number of ordered pairs predicting different goals separated by each test.
    def score(x):
        return sum(
            a[x] != b[x] and a[target] != b[target] for a, b in combinations(models, 2)
        )

    return max(available, key=score)


def assess(t, ordinary, read, policy, order):
    models = SPACE
    base = ordinary
    events = []
    for i in range(4):
        if policy in ("ordinary", "confidence") or not models:
            break
        if policy == "periodic" and i >= 1:
            break
        if policy == "guard" and i >= 2:
            break
        if policy in ("target", "adequacy") and len({m[t] for m in models}) == 1:
            break
        available = [x for x in order if x not in dict(events)]
        x = (
            question(models, available, t)
            if policy in ("target", "adequacy")
            else available[0]
        )
        y = read(x)
        events.append((x, y))
        models = tuple(m for m in models if m[x] == y)
        base = tuple(m for m in base if m[x] == y)
    candidates = base if base else models
    if policy in ("adequacy", "confidence"):
        candidates = models
    values = {m[t] for m in candidates}
    answer = next(iter(values)) if len(values) == 1 else None
    if policy == "confidence":
        winner, count = Counter(m[t] for m in models).most_common(1)[0]
        answer = winner if count / len(models) >= 0.8 else None
    return dict(
        answer=answer,
        detected=not base,
        remaining=len(models),
        events=events,
        unresolved="outside vocabulary"
        if not models
        else "target ambiguity"
        if answer is None
        else "",
        confidence=max(Counter(m[t] for m in candidates).values(), default=0)
        / max(1, len(candidates)),
    )


def resolve(initial, channel, witnesses, check, mode, coin):
    evidence = list(initial)
    consulted = False
    if channel in ("sensor", "alternative"):
        evidence.append(("probe", witnesses[0]))
    if channel == "peer" and (
        mode == "always"
        or (mode == "directed" and not evidence)
        or (mode == "random" and coin)
    ):
        consulted = True
        if witnesses[0] == witnesses[1] and (check is None or check == witnesses[0]):
            evidence.append(("proposal", witnesses[0]))
    return (evidence[0][1] if evidence else None), consulted, evidence
