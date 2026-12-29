# SPDX-License-Identifier: MPL-2.0
"""Pairwise ordinal prototypes. No assumed intention before a developing choice."""

from random import Random
from itertools import combinations


def play(seed, policy, kind="stable", reverse=False):
    r = Random(f"design/{seed}")
    target = None if kind in ("develop", "reject") else r.randrange(8)
    start = target
    live = list(range(8))
    steps = []
    for turn in range(7):
        if len(live) <= 1:
            break
        pairs = list(combinations(live, 2))
        if policy == "random":
            a, b = r.choice(pairs)
        elif policy == "diverse":
            a, b = live[0], live[-1]
        elif policy == "revise":
            a, b = live[:2]
        elif policy == "abstract":
            if kind in ("tacit", "develop", "reject"):
                break
            a, b = live[0], live[-1]
        else:
            a, b = min(
                pairs,
                key=lambda p: abs(sum(2 * x <= sum(p) for x in live) * 2 - len(live)),
            )
        if reverse:
            a, b = b, a
        if kind == "reject":
            return dict(
                initial=None, final=None, steps=[[a, b, None]], identified=False
            )
        if target is None:
            target = a
        if kind == "change" and turn == 1:
            target = 7 - target
        if kind == "unstable":
            target = r.randrange(8)
        if kind == "partial" and turn == 1:
            break

        def vote(x):
            return min((a, b), key=lambda v: (abs(x - v), v))

        choice = vote(target)
        steps.append([a, b, choice])
        live = [x for x in live if vote(x) == choice]
    return dict(
        initial=start,
        final=target,
        steps=steps,
        remaining=live,
        identified=live == [target],
    )
