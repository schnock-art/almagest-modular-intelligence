"""Paired cache comparisons using identical full-feedback trajectories."""
from itertools import product
from math import floor
from statistics import median

PROFILES = ("repeat", "blocks", "churn", "diverse", "drift", "rare")
SEEDS = range(32211, 32214)


def design():
    return list(product(SEEDS, PROFILES, (8, 32), (1, 4)))


def summarize(rows):
    groups = {}
    for result in rows.values():
        for row in result.values():
            m = row["metrics"]
            ns, first, rest = map(median, zip(*row["ns"]))
            row.update(ns_per_request=ns, first=first, rest=rest, throughput=1e9/ns,
                       coverage=1-m["abstain"]/1024, plan_rate=m["plans"]/1024,
                       structural_rate=m["structural_hits"]/m["candidates"],
                       score_rate=m["score_hits"]/m["admitted"] if m["admitted"] else None)
    for name, n, d in product(PROFILES, (8, 32), (1, 4)):
        batch = [rows[s, name, n, d] for s in SEEDS]
        for method in ("Exact", "Structure", "Incremental", "Adaptive"):
            ratios = [a[method]["ns_per_request"]/a["Fresh"]["ns_per_request"] for a in batch]
            def delta(k):
                return sum(a[method]["metrics"][k]-a["Fresh"]["metrics"][k] for a in batch)
            ok = all(a[method]["metrics"]["unsafe_count"] == 0 for a in batch)
            if method == "Adaptive":
                ok &= (delta("utility") >= -.05*3072 and delta("correct") >= 0
                       and delta("wrong") <= 0 and delta("abstain") <= 0)
            else:
                ok &= delta("differences") == 0
            passed = ok and median(ratios) <= .9 and max(ratios) < 1
            failed = not ok or median(ratios) >= 1
            count = None
            if name == "repeat":
                fresh = median(a["Fresh"]["ns_per_request"] for a in batch)
                cold = median(a[method]["first"] for a in batch)
                warm = median(a[method]["rest"] for a in batch)
                if warm < fresh:
                    count = max(1, floor((cold-warm)/(fresh-warm))+1)
            groups[f"{name}/{n}/{d}/{method}"] = dict(ratios=ratios, break_even=count,
                quality=ok, utility_delta=delta("utility")/3072,
                verdict="accept" if passed else "reject" if failed else "inconclusive")
    return groups
