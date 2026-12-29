# SPDX-License-Identifier: MPL-2.0
"""Replay, audit information boundaries and independently count solved partitions."""

import json, sys
from itertools import product
from lc_review import LOCK, review, ROOT
from lc_trial import records, collect, PANELS
from lc_world import cases, graded
from lc_questions import plan
from lc_extra import challenge
from lc_replies import study as replies
from m314_store import digest


def logical(r):
    return {
        k: v
        for k, v in r.items()
        if not k.endswith("_ns") and k not in ("matched_adaptive", "matched_simple")
    }


def audit(n):
    if not __debug__:
        raise ValueError("assertions required")
    checked = 0
    for name, key in json.loads((ROOT / "docs/l4c-seal.json").read_text()).items():
        assert digest((ROOT / "fixtures/l4c" / name).read_bytes()) == key
    for panel in ("regression", "fresh"):
        for seed, row in enumerate(records(n, panel, LOCK), PANELS[panel][0]):
            assert logical(row) == logical(collect(seed, LOCK))
            for pts, refs, op, truth in graded(seed):
                vals = []
                for x, y, valid in pts:
                    a, b = [
                        sum(u <= v for u in ref) / 31 for v, ref in zip((x, y), refs)
                    ]
                    if op == "not":
                        a = 1 - a
                    if op == "very":
                        a *= a
                    vals.append((max if op == "either" else min)(a, b) if valid else -1)
                assert truth == [
                    i for i, v in enumerate(vals) if abs(v - max(vals)) < 1e-10
                ]
            for f, k, (w, actual, y) in cases(seed):
                assert not {
                    "actual",
                    "answer",
                    "truth",
                    "channel",
                    "seed",
                }.intersection(w)
                ids, value, q = plan(w, "error", 0)
                if k == "balanced":
                    question = next(x for x in w["questions"] if x["name"] == q)
                    assert not question["private"]
                    assert all(
                        question["values"][i] != question["values"][j]
                        or w["goal"][i] == w["goal"][j]
                        for i, j in product(ids, repeat=2)
                    )
                    assert y == w["goal"][actual]
                if k == "blind":
                    assert value != y
                if k in ("missing", "impossible"):
                    assert value is None and q is None
                if k in ("history", "constraint", "shared"):
                    assert value == y and not q
            checked += 1
    if n == "1":
        for name, result in (
            ("results", review(n)),
            ("extra", challenge()),
            ("replies", replies()),
        ):
            assert json.loads(
                (ROOT / f"docs/l4c-{name}.json").read_text()
            ) == json.loads(json.dumps(result))
    return dict(blocks=checked, verified=True)


if __name__ == "__main__":
    print(audit(sys.argv[1]))
