# SPDX-License-Identifier: MPL-2.0
"""Replay plus independent finite and accounting checks. No bootstrap dependence."""

import json
from collections import Counter
from xc_trial import records, build, PANELS
from xc_review import aggregate, calibration
from xc_extra import supplement
from m314_store import ROOT


def semantic(row):
    r = json.loads(json.dumps(row))
    del r["assessment"]
    for v in r["evidence"].values():
        for e in v["trials"].values():
            del e["ns"]
    for m in r["matrix"]:
        del m["search_ns"]
        for result in m["results"].values():
            del result[2:4]
    for work in r["work"].values():
        for jobs, cost in work.values():
            cost.clear()
            for job in jobs:
                del job[2:4]
    return r


def alternatives():
    d = range(8)
    tables = set()
    for b in d:
        tables.add(tuple((x + b) & 7 for x in d))
        tables.add(tuple((b - x) & 7 for x in d))
        tables.add(tuple(x ^ b for x in d))
        for y in d:
            tables.add(tuple(y if x == b else b if x == y else x for x in d))
    return tables


def audit(number):
    dev = calibration(records(number, "development"))
    tables = alternatives()
    counts = Counter()
    for panel in ("stable", "fresh"):
        rows = records(number, panel)
        for n, r in enumerate(rows, PANELS[panel][0]):
            assert semantic(r) == semantic(build(n, None))
            for w in r["evidence"].values():
                t = w["t"]
                for mode, result in w["trials"].items():
                    seen = dict(result["events"])
                    assert len(seen) == len(result["events"]) <= 4 and t not in seen
                    assert all(w["world"][i] == y for i, y in seen.items())
                    counts["transcripts"] += 1
                    if mode == "adequacy":
                        fits = [
                            m for m in tables if all(m[i] == y for i, y in seen.items())
                        ]
                        assert len(fits) == result["remaining"]
                        guesses = {v[t] for v in fits}
                        assert result["answer"] == (
                            guesses.pop() if len(guesses) == 1 else None
                        )
                        if (
                            result["answer"] is not None
                            and result["answer"] != w["world"][t]
                        ):
                            assert tuple(w["world"]) not in tables
                            counts["omission_errors"] += 1
            for m in r["matrix"]:
                possible = {
                    k
                    for k, v in m["menu"].items()
                    if v["available"] and v["price"] <= m["budget"]
                }
                assert possible == set(m["results"])
                assert all((k in possible or k is None) for k in m["selected"].values())
                counts["executed"] += len(possible)
                if panel == "fresh":
                    for name, k in m["selected"].items():
                        counts[name] += int(k is not None and m["results"][k][0])
            for mode in ("random", "always", "local", "directed"):
                pair = [p for p in r["twins"] if p[0] == mode and p[1] == "sealed"]
                assert (
                    len(pair) == 2
                    and {p[2] for p in pair} == {0, 1}
                    and all(p[3:] == [None, False, []] for p in pair)
                )
            for arms in r["work"].values():
                for jobs, cost in arms.values():
                    assert sum(j[2] for j in jobs) <= cost[0]
                    assert all(
                        j[4] <= 16 and j[1] == "delivered" and j[0] for j in jobs
                    )
                    counts["services"] += len(jobs)
    report = aggregate(rows, dev)
    assert counts["integrated"] - counts[dev["fixed"]] == report["forecast"]["F06"][0]
    if number == "2":
        assert report == json.loads((ROOT / "docs/x11-results.json").read_text())
    return dict(verified=counts, development=dev)


if __name__ == "__main__":
    import sys

    print(audit(sys.argv[1]))
    assert supplement("1") == json.loads((ROOT / "docs/x11-extra.json").read_text())
