# SPDX-License-Identifier: MPL-2.0
"""Replay immutable records and check endpoints independently of the solver."""

import json, sys
from lb_study import records, worker, block, PANELS
from lb_transfer import networks
from lb_cache import stream
from lb_review import review
from lb_follow import follow
from m314_store import ROOT


def logical(r):
    r = json.loads(json.dumps(r))
    del r["session_ns"]
    for x in r["loss"]:
        for v in x["scores"].values():
            v.pop()
    for x in r["transfer"]:
        del x["ns"]
    for tree in r["inventory"].values():
        for v in tree.values():
            del v["wall"], v["cpu"]
    return r


def audit(n):
    if not __debug__:
        raise ValueError("assertions required")
    count = 0
    for panel in ("stable", "fresh"):
        rows = records(n, panel)
        with worker() as w:
            for seed, row in enumerate(rows, PANELS[panel][0]):
                assert logical(row) == logical(block(seed, w))
                for j, ((_, t, g, _, _, _), r) in enumerate(
                    zip(networks(seed), row["transfer"], strict=True)
                ):
                    edges = t.edges(t.limit if g == "spread" else 1)
                    reached = {b for a, b in edges if a == t.root}
                    if g == "spread":
                        for _ in range(len(edges)):
                            reached |= {b for a, b in edges if a in reached}
                    assert r["truth"] == len(reached) and r["oracle"] == (j < 4)
                    assert r["result"] == (len(reached) if j < 4 else None)
                for k in (4, 64):
                    events, truth = stream(seed, k)
                    live = {}
                    for (_, patch, allowed), answer in zip(events, truth, strict=True):
                        live.update(patch)
                        v = sum(
                            (a, b[0]) == ("valves", "red")
                            for pair in live.values()
                            for a, b in zip(*pair, strict=True)
                        )
                        assert answer == (v, v >= 10, v % 2, allowed)
                    for policy in ("current", "dependencies", "selective", "prefix"):
                        assert row["inventory"][str(k)][policy]["correct"] == k
                count += 1
    if n == "1":
        for name, data in (("results", review(n)), ("extra", follow())):
            assert json.loads(
                (ROOT / f"docs/l4b-{name}.json").read_text()
            ) == json.loads(json.dumps(data))
    return dict(blocks=count, verified=True)


if __name__ == "__main__":
    print(audit(sys.argv[1]))
