# SPDX-License-Identifier: MPL-2.0
"""Aggregate private inference timings and advancing counters without exporting text."""

import json
from statistics import median
from ld_infer import DIR, session, decode, paired


def cost(n):
    cases = {r["id"]: r["f"] for r in paired()}
    result = {}
    for name in ("cpu", "small", "large"):
        bank = session(n, name)
        loads = [
            json.loads(line)
            for line in (DIR / n / "main" / name / "loads.jsonl")
            .read_text()
            .splitlines()
        ]
        result[name] = dict(
            cold=[
                dict(
                    load=r["load_duration"],
                    wall=r["ns"],
                    resident=r["resident"],
                    vram=r["vram"],
                )
                for meta, r in loads
            ]
        )
        for route in sorted({k for _, k in bank}):
            items = [(cases[i], v) for (i, k), v in bank.items() if k == route]
            rows = [v for _, v in items]
            sums = {
                k: sum(r[k] or 0 for r in rows)
                for k in (
                    "ns",
                    "cpu",
                    "prompt_eval_count",
                    "prompt_eval_duration",
                    "eval_count",
                    "eval_duration",
                    "load_duration",
                )
            }
            gpu = [
                r["samples"][-1][2] - r["samples"][0][2]
                for r in rows
                if r["samples"][0][2] is not None and r["samples"][-1][2] is not None
            ]
            pkg = [r["pkg"] for r in rows if r["pkg"] is not None]
            usable = [r for r in rows if r["samples"][0][3] is not None]
            result[name][route] = dict(
                n=len(rows),
                totals=sums,
                median_ns=median(r["ns"] for r in rows),
                peak_bytes=max(r["peak"] for r in rows),
                vram=max(r["vram"] for r in rows),
                min_free=min(
                    (x[3] for r in usable for x in r["samples"] if x[3] is not None),
                    default=None,
                ),
                limits=sum(r["done_reason"] == "length" for r in rows),
                invalid=sum(None in decode(v, f, route) for f, v in items),
                package_samples=len(pkg),
                package_j=sum(pkg) if len(pkg) == len(rows) else None,
                gpu_samples=len(gpu),
                gpu_j=sum(gpu) / 1000
                if len(gpu) == len(rows) and min(gpu) >= 0 and sum(gpu) > 0
                else None,
            )
    return result
