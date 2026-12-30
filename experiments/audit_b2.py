# SPDX-License-Identifier: MPL-2.0
"""Independent recount from local raw arrays and original trial snapshots."""

import json, tempfile, statistics
from collections import Counter
from b2_model import ROOT
from b2_store import Store
from b2_report import report
from b2_score import run
from test_b2 import negatives


def audit():
    if not __debug__:
        raise ValueError("assertions required")
    docs = ROOT / "docs"
    frozen = json.loads((docs / "b2-results.json").read_bytes())
    observed = report()
    for x in [frozen, observed]:
        x["language"].pop("verification_ns")
    assert observed == frozen
    with tempfile.TemporaryDirectory() as d:
        s = Store(d)
        controls = negatives(s)
        s.close()
    s = Store(scope="calibration")
    assert s.verify() == 0
    counts = Counter()
    for (i,) in s.db.execute(
        "select id from nodes where scope=? and kind='word'", (s.scope,)
    ):
        d = s.read(i)
        req = d["request"]
        if req["style"] == "free":
            continue
        raw = s.read(s.read(d["parents"][0])["parents"][0])["value"]
        text = d["value"]["text"]
        if raw["done_reason"] == "stop":
            assert json.loads(raw["response"])[req["slot"]] == text
        counts["slots"] += 1
        if text:
            counts["parsed"] += 1
    s.close()
    stats = observed["language"]["slots"]
    assert counts["slots"] == 1000 and counts["parsed"] == sum(
        x["parsed"] for x in stats.values()
    )
    s = Store(scope="regression")
    assert not s.verify()
    with s.transaction():
        for change, draw, ev, n, m in [
            (False, "fresh", 1, 40, "small"),
            (False, 0, 2, 40, "small"),
            (True, 0, 1, 40, "small"),
            (True, "independent", 1, 40, "small"),
            (False, 0, 1, 44, "small"),
            (False, 0, 1, 40, "large"),
        ]:
            r = run(s, n, change, draw, ev, True, model=m)
            assert r["stats"]["raw_hit"] == n and not r["stats"].get("calls")
    s.close()
    t = frozen["trial"]
    assert (
        t["resume"]["stats"]["raw_hit"] == 10 and t["rescore"]["stats"]["raw_hit"] == 40
    )
    assert t["selective"]["stats"]["calls"] == 2 and t["expand"]["stats"]["calls"] == 4
    return dict(
        negative_controls=controls,
        false_hits=0,
        F01=1
        - statistics.median(x["seconds"] for x in t["replay"]) / t["fresh"]["seconds"],
        F12=1 - t["selective"]["seconds"] / t["full"]["seconds"],
        **counts,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
