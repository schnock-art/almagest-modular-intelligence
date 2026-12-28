"""Replay, fresh crossed controls and deliberate missing edges."""

import json, sys
from dataclasses import replace
from f34_text import Goal, KINDS
from f34_trial import records, trial, delivery, build, judge, observe, accepts, cv


def audit(n):
    key, rs = records(n)
    for i, r in enumerate(rs):
        t = trial(i)
        for record in (r, t):
            for k, v in record["costs"].items():
                record["costs"][k] = v[2:]
        assert r == json.loads(json.dumps(t))
    outcomes = [0] * 4
    broken = 0
    for i in range(48):
        j = i % 12
        seed = 5400000 + i
        g = Goal(
            KINDS[i // 12],
            3 + j % 4,
            "cool" if j % 2 else "mostly warm",
            "row" if (j // 2) % 2 else "ring",
            "near" if j % 3 == 0 else "wide",
        )
        ps = build(g, seed, 0, "aware")
        rgb = delivery(g, ps)
        for kind in KINDS:
            q = replace(g, kind=kind)
            outcomes[int(kind != g.kind)] += int(judge(q, rgb))
            outcomes[2 + int(kind != g.kind)] += int(accepts(q, observe(rgb)))
        if g.kind == "nodes":
            a, b = ps[:2]
            cv.circle(
                rgb := rgb.copy(),
                (round((a.x + b.x) / 2), round((a.y + b.y) / 2)),
                4,
                (25, 45, 80),
                -1,
            )
            broken += int(judge(g, rgb))
    return dict(key=key, replay=len(rs), crossed=outcomes, broken_link_accepted=broken)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(audit(int(sys.argv[1]))))
