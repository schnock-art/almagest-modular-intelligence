# SPDX-License-Identifier: MPL-2.0
"""Read-only census of the completed campaign. Print aggregate evidence only."""

import argparse
from collections import Counter, defaultdict
import json
import sqlite3
from time import perf_counter
from pathlib import Path

from b21_run import job_request
from b21_summary import Summary
from b2_store import Store, key


def audit(root):
    started = perf_counter()
    manifest = json.loads((root / "campaign.json").read_bytes())
    saved = json.loads((root / "summary.json").read_bytes())
    with sqlite3.connect(
        (root / "library.sqlite3").as_uri() + "?mode=ro", uri=True
    ) as db:
        db.execute("pragma query_only=on")
        integrity = db.execute("pragma integrity_check").fetchone()[0]
        assert integrity == "ok"
        state = json.loads(db.execute("select body from b21_state").fetchone()[0])
        assert state["config"] == manifest and state["reason"] == "completed"
        s = Store.__new__(Store)
        from b2_store import POLICY

        s.db, s.scope, s.policy = db, "development", POLICY
        summary = Summary()
        pairs = defaultdict(set)
        raw_handles = set()
        flags = Counter()
        start = perf_counter()
        for n, (handle,) in enumerate(
            db.execute("select id from nodes where kind='b21-call' order by rowid")
        ):
            row = s.read(handle)
            job = row["request"]
            (rid,) = row["parents"]
            raw = s.read(rid)
            assert job["number"] == n and raw["request"] == job_request(job)
            assert raw["value"]["model"] == manifest["pins"][job["model"]]
            assert raw["value"]["vram"] > 0
            decisions = summary.add(job, raw["value"], rid)
            assert decisions == row["value"]["decisions"]
            t = job["task"]
            f = job["family"]
            assert not t["permissions"]
            if f == "arithmetic":
                x, y = t["evidence"]
                assert t["answer"] == (
                    sum([x] * y) if t["action"] == "multiply" else sum((x, y))
                )
            if f == "spatial":
                anchor = next(k for k, v in t["evidence"].items() if v == 0)
                ordered = sorted(t["evidence"], key=t["evidence"].get)
                assert (
                    t["answer"]
                    == ordered[
                        ordered.index(anchor) + (-1 if t["action"] == "left" else 1)
                    ]
                )
            pairs[key([t, job["arm"], job["draw"]])].add((job["model"], job["k"]))
            raw_handles.add(rid)
            flags[raw["value"].get("done_reason") or "missing"] += 1
        replay_s = perf_counter() - start
        g = summary.by["all"]
        assert len(raw_handles) == state["calls"] == g["calls"]
        assert db.execute("select count(*) from nodes where kind='raw'").fetchone()[
            0
        ] == len(raw_handles)
        assert summary.by == saved["groups"]
        assert json.loads(json.dumps(summary.sample)) == json.loads(
            (root / "private-audit.json").read_bytes()
        )
        assert g["slots"] == manifest["maximum"]
        expected = {(m, k) for m in manifest["models"] for k in (1, manifest["batch"])}
        assert all(p == expected for p in pairs.values())
        return dict(
            calls=g["calls"],
            slots=g["slots"],
            matched_intentions=len(pairs),
            endings=flags,
            groups=summary.by,
            costs=summary.cost,
            arm_distinct={
                k: len(summary.seen[k])
                for k in ["fixed", "directed", "single", "batch"]
            },
            late_patterns=sum(
                v > 0.75 * summary.by["fixed"]["ns"] for v in summary.fixed.values()
            ),
            replay_s=replay_s,
            audit_s=perf_counter() - started,
            active_s=state["elapsed"],
            attempt_accounting=state["cache"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    print(json.dumps(audit(parser.parse_args().root.resolve()), indent=2))
