# SPDX-License-Identifier: MPL-2.0
"""Independent checks on retained rows plus full deterministic replay."""

import json, sys
from x_world import block, rare
from x_trial import records, trial


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k not in ("stages", "wall", "cpu")}
    if isinstance(x, list):
        return list(map(clean, x))
    return x


def audit(n):
    checked = delivered = errors = 0
    for panel in ("stable", "fresh"):
        for i, row in enumerate(records(n, panel)):
            for c in block(i, panel):
                v = c.view
                if v.unit == "bits":
                    assert set(v.data).isdisjoint(dict(c.checks)) and set(
                        v.data
                    ).isdisjoint(c.pool)
                    truth = list(map(c.ref, v.data))
                else:
                    truth = []
                    for x in v.data:
                        flags = {int(y * c.gain > v.limit) for y in range(x - 1, x + 2)}
                        truth.append(flags.pop() if len(flags) == 1 else -1)
                assert truth == list(c.truth)
                logs = list(row[c.kind].values())
                if c.kind == "lesson":
                    logs += row["fresh"] + row["retained"]
                if c.kind == "drift":
                    logs.append(row["low"])
                for log in logs:
                    checked += 1
                    sent = log["status"] == "delivered"
                    if sent:
                        delivered += 1
                        got = log.get("bits", truth)
                        if v.goal == "garden":
                            assert got == log["readbacks"][-1][1]
                        errors += int(got != truth)
                        assert log["success"] == (got == truth)
                    else:
                        assert not log["success"]
                    assert log["wall"] > 0 and log.get("questions", 0) <= 16
            if panel == "fresh":
                x, a, _, b = rare(i)
                assert row["miss"][:2] == [int(x not in a), int(x not in b[:8])]
            assert clean(row) == clean(json.loads(json.dumps(trial(i, panel))))
    return dict(checked=checked, delivered=delivered, incorrect=errors)


if __name__ == "__main__":
    print(audit(sys.argv[1]))
