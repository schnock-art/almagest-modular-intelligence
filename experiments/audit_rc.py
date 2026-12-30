# SPDX-License-Identifier: MPL-2.0
"""Independent endpoints, source seals and regeneration of all nonclock records."""

from itertools import product
from collections import Counter
import json, sys
from rc_trial import samples, records, evaluate, PANELS, sealed, recover, ROOT
from rc_review import review
from rc_follow import study
from rc_world import block
from rc_roles import parse
from rc_state import history, scope


def verify():
    for n in range(6):
        for xs in product(("red", "blue"), repeat=n):
            obs = [(x, bool(i % 2)) for i, x in enumerate(xs)]
            assert scope("not all red", obs) == (not all(x == "red" for x in xs))
            assert scope("all nonred", obs) == all(x != "red" for x in xs)
            assert scope("except nonred", obs) == [
                i for i, x in enumerate(xs) if x == "red"
            ]
            assert scope("except red", obs, False) is None
    for seq in product(
        ("I observed blue", "I meant blue", "I now prefer blue", "I meant red"),
        repeat=3,
    ):
        state = ["red"] * 3
        for text, result in zip(seq, history(seq), strict=True):
            state[{"observed": 0, "meant": 1, "now": 2}[text.split()[1]]] = (
                text.split()[-1]
            )
            assert tuple(state) == result
    return True


def audit(n):
    if not __debug__:
        raise ValueError("assertions required")
    verify()
    panels = records(n)
    for k, rows in panels.items():
        for seed, r in enumerate(rows, PANELS[k][0]):
            expected = block(seed)
            for key in ("local", "full"):
                assert r.pop(key) > 0
                expected.pop(key)
            assert dict(expected) == r
    totals = Counter()
    for row in samples():
        a, f, y, text, j = row
        decision = parse(text, "standalone" if f in ("edit", "protect") else "reply")
        hit = (decision["target"] or "hold") == y
        if f in ("protect", "exclude"):
            hit &= set(decision["protected"]) == {"red", "blue"} - {y}
        if f == "protect":
            hit &= decision["operation"] == "select"
        if f == "edit":
            hit &= (
                decision["preserve"] == {"count": 5, "layout": "ring"}
                and decision["operation"] == "edit"
            )
        assert hit == evaluate(row)["ok"] and not decision["permissions"]
        totals[f] += hit
    for s in sealed("recovery"):
        inputs = {k: v for k, v in s.items() if k not in ("target", "recoverable")}
        for limit in (1, 2, 3, 5):
            out = recover(inputs, "adaptive", limit)
            assert out == recover(s, "adaptive", limit) and len(out["trace"]) <= limit
    if n == "1":
        for label, result in (("results", review(n)), ("extra", study())):
            assert json.loads(
                (ROOT / f"docs/l4c1-{label}.json").read_text()
            ) == json.loads(json.dumps(result))
    return dict(blocks=sum(map(len, panels.values())), hits=totals, verified=True)


if __name__ == "__main__":
    print(audit(sys.argv[1]))
