"""Finite hypothesis filtering. No outcome labels or environment identifier."""

import math
import random
from collections import Counter
from time import perf_counter_ns as now

from m314_store import digest, encode
from o1_art import BLUE, RED

STATES = [(x, y) for x in (0, 6, 12) for y in (0, 1)]
TESTS = ["zero", "span", "blank"]


def answer(t, h):
    x, y = h
    if t["domain"] == "art":
        return (0 if t["kind"] == "relative" else -x, BLUE if y else RED)
    a, b = t["raw"]
    return (b - a if t["kind"] == "relative" else a - x) / (1 + y)


def distribution(t, belief):
    values = Counter()
    for h, p in belief.items():
        values[answer(t, h)] += p
    return values


def estimate(t, belief):
    v = distribution(t, belief)
    return v.most_common(1)[0] if v else (None, 0.0)


def expectation(h, q):
    return h[0] if q == "zero" else h[1] if q == "span" else 0


def partition(t, b, q):
    groups = {}
    for h, w in b.items():
        groups.setdefault(expectation(h, q), {})[h] = w
    expected = sum(estimate(t, group)[1] for group in groups.values())
    return max(0.0, expected - estimate(t, b)[1])


def entropy(t, b):
    return -sum(p * math.log2(p) for p in distribution(t, b).values() if p)


def resolve(t, prior, policy, ask, coin=0, initial=None):
    start = now()
    b = dict(zip(STATES, prior))
    if initial or t.get("declared"):
        for q, x in (initial or t["declared"]).items():
            b = {h: p for h, p in b.items() if expectation(h, q) == x}
    if not b:
        raise ValueError("incompatible history")
    b = {h: w / sum(b.values()) for h, w in b.items()}
    action, confidence = estimate(t, b)
    before = dict(action=action, confidence=confidence, entropy=entropy(t, b))
    trace = []
    spent = 0
    tests = TESTS.copy()
    if policy == "random":
        tests.remove("blank")
        random.Random(coin).shuffle(tests)
    while tests:
        if policy == "passive":
            break
        if policy == "blank" and trace:
            break
        if policy == "random" and trace:
            break
        if policy == "fixed" and len(trace) == 2:
            break
        if policy == "single" and trace:
            break
        if policy == "robust_span" and trace:
            break
        gains = {}
        if policy in ("full", "fixed", "random"):
            q = tests[0]
        elif policy == "blank":
            q = "blank"
        elif policy == "robust_span":
            q = "span"
        else:
            if len(distribution(t, b)) == 1:
                break
            gains = {q: partition(t, b, q) for q in tests}
            q = max(gains, key=gains.get)
            if policy == "cost" and gains[q] <= 0.06:
                break
            if policy == "single" and not trace:
                pass
            elif gains[q] < 1e-10:
                break
        tests.remove(q)
        tick = now()
        value = ask(q)
        elapsed = now() - tick
        spent += elapsed
        b = {h: p for h, p in b.items() if expectation(h, q) == value}
        if b:
            b = {h: w / sum(b.values()) for h, w in b.items()}
        trace.append(
            dict(
                source="observed synthetic reference",
                test=q,
                predicted_gains=gains,
                value=value,
                ns=elapsed,
                survivors=len(b),
            )
        )
        if not b:
            break
    action, confidence = estimate(t, b)
    if policy == "cautious" and (confidence < 0.95 or t.get("volatile")):
        action = None
    return dict(
        goal=digest(encode(t)),
        before=before,
        tests=trace,
        action=action,
        confidence=min(confidence, 1),
        compatible=list(b),
        information=before["entropy"] - entropy(t, b),
        probe_ns=spent,
        controller_ns=now() - start - spent,
    )


def recall(history, policy, tick, previous):
    if not history:
        return False
    if policy == "permanent":
        return True
    if policy == "periodic":
        return tick - history["time"] < 3
    if policy == "reactive":
        return not previous
    return False
