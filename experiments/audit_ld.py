# SPDX-License-Identifier: MPL-2.0
"""Cross-check public evidence and independently recount private decisions."""

import json
from collections import Counter
from ld_infer import panel, paired, lock, session, ROOT
from ld_review import LOCK, results, deterministic_scores, totals, oracle
from ld_port import LABELS, execute, evidence, CODES, NUMERIC, deterministic
from ld_world import aggregate


def read(name):
    return json.loads((ROOT / f"docs/l4d-{name}.json").read_bytes())


def logical(d):
    if isinstance(d, dict):
        return {
            k: logical(v)
            for k, v in d.items()
            if k not in ("ns", "unmatched") and not k.endswith("_ns")
        }
    return d


def replay():
    if not __debug__:
        raise ValueError("assertions required")
    d = read("results")
    assert totals(deterministic_scores()) == d["all"]
    assert logical(aggregate(770000, 160)) == logical(d["controlled"])
    assert len(panel()) == 1200 and len(paired()) == 400
    for r in paired():
        f = r["f"]
        for seed in (50000, 60000):
            e = evidence(f, seed + r["id"])
            for y in range(len(LABELS[f])):
                assert execute(f, y, e) == oracle(f, y, e)
    return {"panel": 1200, "worlds": 16800, "private_models": "aggregates only"}


def audit():
    from ld_cost import cost
    from ld_gallery import check_private, gallery
    from ld_external import study
    from ld_extra import supplement

    from ld_sensitivity import study_routes

    replay()
    assert study_routes() == read("sensitivity")
    assert lock("1") == LOCK
    d = read("results")
    assert logical(results("1")) == logical(d)
    assert cost("1") == read("cost")
    assert supplement("1") == read("extra")["results"]
    assert study() == read("external")
    check_private("1")
    gallery()
    for tag in ("small", "large"):
        b = session("1", tag)
        c = Counter()
        for row in paired():
            f, i, y = row["f"], row["id"], row["y"]
            key = CODES[y]
            single, direct, four = [
                json.loads(b[i, k]["response"]) for k in ("single", "direct", "four")
            ]
            c["single_code"] += single == key
            c["four_oracle"] += key in four
            c["four_first"] += four[0] == key
            c["four_distinct"] += len(set(four))
            want = oracle(f, y, evidence(f, 50000 + i)) if f in NUMERIC else key
            c["direct_answer"] += direct == want
            a = deterministic(f, row["text"], LOCK["det"])
            selected = (
                CODES[a]
                if a is not None and CODES[a] in four
                else max(four, key=four.count)
            )
            c["four_assist"] += selected == key
        assert all(d["paired"][tag + k] == v for k, v in c.items())
    print(
        "Public replay, independent code and answer recount, cost, external, host and gallery verified."
    )


if __name__ == "__main__":
    audit()
