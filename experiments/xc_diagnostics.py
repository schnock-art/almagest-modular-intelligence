# SPDX-License-Identifier: MPL-2.0
"""Descriptive reanalysis only. No new policy fitting or execution."""

import json, sys
from collections import Counter
import numpy as np
from xc_trial import records
from xc_review import calibration, outcome


def describe(n):
    dev = records(n, "development")
    rows = records(n, "fresh")
    profile = calibration(dev)
    result = {}
    for kind in profile["prediction"]:
        times = {}
        for tag, sample in [("development", dev), ("evaluation", rows)]:
            times[tag] = {
                mode: sum(r["work"][kind][mode][1][0] for r in sample) / len(sample)
                for mode in ("fresh", "adaptive", "retain")
            }
        tally = Counter()
        for r in rows:
            for job in r["work"][kind]["fresh"][0]:
                stages = job[3]
                k = max(stages, key=stages.get)
                tally["total"] += 1
                tally["all_correct"] += k == profile["prediction"][kind]
                if 2 * stages[k] > sum(stages.values()):
                    tally["clear"] += 1
                    tally["identified"] += k == profile["prediction"][kind]
            tally["stale_or_failed_checks"] += sum(
                j[5] > 1 for j in r["work"][kind]["retain"][0]
            )
        result[kind] = dict(times=times, dominance=tally)
    counts = Counter()
    for r in rows:
        for m in r["matrix"]:
            count = len(m["results"])
            counts[str(count)] += 1
            k = m["selected"]["integrated"]
            if k:
                counts[k] += 1
                counts[k + "_ok"] += outcome(m, "integrated")
            if count == 3:
                for p in m["selected"]:
                    counts["three_" + p] += outcome(m, p)
            elif count >= 2:
                for p in m["selected"]:
                    counts["two_" + p] += outcome(m, p)
    result["routes"] = counts
    result["development"] = {
        p: sum(outcome(m, p) for r in dev for m in r["matrix"])
        for p in dev[0]["matrix"][0]["selected"]
    }
    draws = np.random.default_rng(11551).integers(0, len(rows), (10000, len(rows)))

    def contrast(key):
        dif = np.array(
            [
                sum(outcome(m, "integrated") - outcome(m, key) for m in r["matrix"]) / 8
                for r in rows
            ]
        )
        return [
            float(dif.mean()),
            *np.quantile(dif[draws].mean(axis=1), [0.025, 0.975]).tolist(),
        ]

    result["all_simple_F07"] = contrast(
        max(
            ("priority", "cheap", "reliable", "history", "efficiency"),
            key=result["development"].get,
        )
    )
    result["strongest_realised_fixed"] = contrast("retained")
    return result


if __name__ == "__main__":
    print(json.dumps(describe(sys.argv[1]), indent=2))
