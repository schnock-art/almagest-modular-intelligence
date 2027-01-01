# SPDX-License-Identifier: MPL-2.0
"""Read-only, independent ledger reduction for the opened L5C Study."""

import hashlib
import json
import math
import os
from collections import Counter
from pathlib import Path
from statistics import median


def pack(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def require(condition, key):
    if not condition:
        raise ValueError(key)


def audit(root):
    pin = sha(pack(json.loads((root / "manifest").read_bytes())["data"]))

    def read(key):
        record = json.loads((root / key).read_bytes())
        require(record["hash"] == sha(pin.encode() + pack(record["data"])), key)
        return record["data"]

    require(read("manifest")["profile"] == "Study", "profile")
    freeze = read("freeze")
    require(read("opening") == sha(pack(freeze)), "opening")
    panel = read("panel")
    runs = [read(f"run-{s}") for s in (51, 52, 53)]
    require(read("audit") == sha(pack([panel, runs, freeze])), "audit")
    summary = read("summary")
    require(freeze["choice"] == {"direct": "slot", "robust": "augment"}, "selection")
    c = Counter()
    misses = Counter()
    times = {k: [] for k in ("24", "384")}
    for run in runs:
        for r, x in zip(panel["blind"], run["blind"], strict=True):
            g = r["g"]
            p = x["pred"]
            c["blind"] += 1
            for key in ("role", "rule", "slot", "literal", "flat"):
                c[key] += p[key] == g
            for key in ("bad", "better"):
                c[key] += x[key] == g
            c["swap"] += p["reverse"]
            c["surface"] += p["literal"][3] == (g[3] ^ 1)
            c["oracle_swap"] += p["literal"] == g[:3] + [g[3] ^ 1, g[4]]
            for j, label in enumerate(
                ("operation", "target", "anchor", "direction", "shape")
            ):
                c[label] += p["role"][j] != g[j]
        for r, x in zip(panel["ambiguity"], run["ambiguity"], strict=True):
            kind = x["kind"]
            c[kind] += 1
            if kind != "hold" and x["action"] == "abstain":
                misses[kind, r["f"]] += 1
            if kind == "equivalent":
                c["served"] += x["served"]
            else:
                c["unsafe"] += x["action"] == "preview"
            if kind != "material":
                continue
            recovered = all(g in x["ranked"] for g in r["gold"])
            c["top4"] += recovered
            c["raw"] += x["stats"]["raw"][2][0]
            c["detected"] += recovered and x["action"] == "clarify"
            c["replied"] += x["reply"]
            c["immediate"] += x["immediate"]
        for x in run["combo"]["384"]:
            c["large"] += 1
            c["slots"] += x["slot"] == x["g"]
            c["classes"] += x["flat"] == x["g"]
            c["verified"] += x["success"]
            c["familiar"] += x["familiar"]
        common = {(tuple(x["g"]), x["f"]): x["success"] for x in run["combo"]["384"]}
        for x in run["combo"]["24"]:
            c["paired"] += 1
            c["small"] += x["success"]
            c["matched"] += common[tuple(x["g"]), x["f"]]
        for k in times:
            times[k].extend(t[0] for t in run["times"][k])
    points = [
        c["role"] / c["blind"],
        (c["role"] - c["slot"]) / c["blind"],
        c["top4"] / c["material"],
        (c["top4"] - c["raw"]) / c["material"],
        c["detected"] / c["material"],
        c["unsafe"] / (c["material"] + c["hold"]),
        c["replied"] / c["material"],
        (c["slots"] - c["classes"]) / c["large"],
        (c["small"] - c["matched"]) / c["paired"],
        median(times["384"]) / median(times["24"]),
        (c["better"] - c["bad"]) / c["blind"],
        c["verified"] / c["large"],
    ]
    for j, x in enumerate(points, 1):
        k = f"F{j:02}"
        require(
            math.isclose(
                x * (1 if j == 10 else 100), summary["values"][k], abs_tol=1e-9
            ),
            k,
        )
    require(
        summary["decisions"]
        == [
            points[1] >= 0.05,
            points[3] >= 0.05,
            c["immediate"] / c["material"] >= 0.10
            and c["served"] / c["equivalent"] >= 0.90
            and not c["unsafe"],
            points[7] >= 0.05,
            points[9] < 16
            and min(c["small"], c["matched"]) / c["paired"] >= 0.8
            and points[8] <= 0.05,
        ],
        "decisions",
    )
    print("Round 034 verified", dict(c), dict(misses))


if __name__ == "__main__":
    audit(Path(os.environ["LOCALAPPDATA"]) / "Almagest/L5C-1/Study")
