"""Separate roles, counterfactuals and observation shift. Exploratory."""

import json
from dataclasses import replace, asdict
from time import perf_counter_ns as now
from f34_text import Goal, parse
from f34_trial import (
    cases,
    delivery,
    judge,
    observe,
    build,
    accepts,
    route,
    features,
    np,
    cv,
)
from a43_learn import SPACE, bit, execute, first, grammar
from a43_trial import search
from m314_store import encode


def message(goal, channel, example):
    if channel == "typed":
        return asdict(goal)
    if channel == "words":
        width = dict(near="near the centre", wide="far apart")[goal.span]
        return f"Place {goal.count} {goal.tone} {goal.kind} in a {goal.layout} {width}."
    if channel == "example":
        return example.copy()
    if channel == "summary":
        return [
            goal.kind,
            goal.count,
            float(sum(p.warm for p, k in observe(example)) / goal.count),
        ]
    return dict(kind=goal.kind, count=goal.count, layout=goal.layout)


def receive(channel, wire):
    # No reference, source seed or block identity.
    if channel == "words":
        p = parse(wire)
        return p["goals"][0] if p["status"] == "interpreted" else None
    if channel == "summary":
        k, n, f = wire
        return Goal(k, n, "mostly warm" if f >= 0.66 else "mostly cool")
    if channel == "example":
        obs = observe(wire)
        if not obs or any(k is None for _, k in obs):
            return None
        n, w, l, r = features([p for p, _ in obs])
        t = (
            "warm"
            if w == n
            else "cool"
            if not w
            else "mostly warm"
            if w * 2 >= n
            else "mostly cool"
        )
        return Goal(
            obs[0][1], n, t, l, "wide" if r > (97 if l == "row" else 68) else "near"
        )
    return Goal(**wire)


def exchange(goal, channel):
    source = build(goal, 5500000, 1, "coherent")
    example = delivery(goal, source)
    t = now()
    payload = message(goal, channel, example)
    wire = json.loads(encode(payload)) if channel != "example" else payload.copy()
    q = receive(channel, wire)
    if channel == "clarify":
        # One ideal answer to a compound question.
        q = replace(q, **json.loads(encode(dict(tone=goal.tone, span=goal.span))))
    if q is None:
        return [0, 0, 0, now() - t]
    parts = build(q, 5600000, 3, "aware")
    rgb = delivery(q, parts)
    elapsed = now() - t
    return [
        int(q == goal),
        int(judge(goal, rgb)),
        float(np.any(rgb != example, axis=2).mean()),
        elapsed,
    ]


def invariant(i):
    g = Goal("flowers", 5, "warm", "ring", "wide")
    seed = 5700000 + i

    def probe(x):
        h = replace(
            g,
            count=5 if bit(x, 0) else 4,
            tone="warm" if bit(x, 1) else "cool",
            span="wide" if bit(x, 2) else "near",
        )
        p = build(h, seed, x >> 3, "aware")
        return int(judge(g, delivery(h, p)))

    ini = [(x, probe(x)) for x in (127, 71, 56, 0)]
    q = [x for x in SPACE if x not in dict(ini)]
    m, log = search(ini, q, probe, "split")
    if m.bit_count() != 1:
        return [len(log), 0, 0]
    c = grammar()[0][first(m)]
    remaining = [x for x in q if x not in {r[0] for r in log}]
    errors = sum(execute(c, x) != probe(x) for x in remaining)
    return [len(log), len(remaining), errors]


def ablate(g, seed):
    rgb = delivery(g, build(g, seed))
    small = cv.resize(cv.resize(rgb, (48, 48)), (256, 256))
    versions = [
        rgb,
        small,
        cv.warpAffine(
            rgb,
            cv.getRotationMatrix2D((128, 128), 0, 0.83),
            (256, 256),
            borderValue=(25, 45, 80),
        ),
        cv.dilate(rgb, np.ones((3, 3), np.uint8)),
        delivery(g, build(g, seed), "lost"),
    ]
    return [[int(accepts(g, observe(v))), int(judge(g, v))] for v in versions]


def study():
    channels = "typed restricted words example summary clarify".split()
    transfers = {k: [] for k in channels}
    changes = []
    budget = []
    allpass = []
    for i in range(48):
        g = cases(i)[0]
        for k in channels:
            transfers[k].append(exchange(g, k))
        changes.append(ablate(g, 5800000 + i))
        budget.append(
            [route(g, 5800000 + i, False, k)[1] for k in (1, 2, 4, 8, 16, 32, 64)]
        )
        allpass.append(
            [
                route(g, 5800000 + i, False, 8, m)[1]
                for m in ("free", "local", "coherent", "grid")
            ]
        )
    return dict(
        communication={k: np.sum(v, axis=0).tolist() for k, v in transfers.items()},
        invariants=[invariant(i) for i in range(4)],
        faults=np.sum(changes, axis=0).tolist(),
        nested=np.sum(budget, axis=0).tolist(),
        methods=np.sum(allpass, axis=0).tolist(),
    )


if __name__ == "__main__":
    print(json.dumps(study()))
