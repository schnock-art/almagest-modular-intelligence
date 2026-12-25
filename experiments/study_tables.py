"""Render descriptive tables from verified study reports. Writes Markdown to stdout."""
import json
import sys
from statistics import mean, median

from study import control


def table(header, rows):
    print("| " + " | ".join(header.split()) + " |")
    print("|" + "---|" * len(header.split()))
    for row in rows:
        print("| " + " | ".join(f"{x:.3f}" if isinstance(x, float) else str(x)
                                 for x in row) + " |")
    print()


def utility(data):
    rows = data["rows"][1:]
    cal = data["rows"][0]["result"]["Shared"]
    print(f"Calibration Shared Brier {cal['brier']:.3f}, utility MAE {cal['mae']:.3f}.\n")
    print("### Primary comparisons\n")
    print("Mean Shared utility gains per request over each column. Bayes measures transfer.\n")
    table("Stream/feedback Fixed Aware Static Bayes Gate",
          ([name, *map(mean, g["gains"].values()), g["transfer"], g["verdict"]]
           for name, g in data["groups"].items()))
    print("### Policy diagnostics\n")
    print("Across 54 evaluation trajectories. U is per request. Regrets, errors, "
          "abstentions and fallbacks are mean totals per trajectory. Accuracy "
          "is conditional on answering. Cost is pooled dispatch ticks per correct.\n")
    outcomes, costs, windows = [], [], []
    for name in rows[0]["result"]:
        b = [r["result"][name] for r in rows]
        def avg(key):
            return mean(a["metrics"][key] for a in b)
        outcomes.append([name, avg("utility")/1024, avg("regret"), avg("constant_regret"),
                         mean(a["accuracy"] for a in b), mean(a["coverage"] for a in b),
                         avg("wrong"), avg("abstain"), avg("fallback"), avg("ticks")/avg("correct")])
        costs.append([name, *(mean(a[k] for a in b) if b[0][k] is not None else "-"
                              for k in ("brier", "mae")),
                      *map(median, zip(*(a["median_ns"] for a in b))),
                      max(a["metrics"]["history_bytes"]+a["metrics"]["ranking_bytes"] for a in b),
                      avg("feedback_ticks"), avg("explore"), avg("explore_ticks"),
                      avg("explore_wrong"), avg("explore_loss")])
        windows.append([name, *map(mean, zip(*(a["metrics"]["windows"] for a in b)))])
    table("Policy U Clairvoyant Constant Accuracy Coverage Wrong Abstain Fallback Cost", outcomes)
    print("Mean Brier and utility MAE on dispatched predictions, median planning and execution "
          "ns, peak history plus ranking bytes, extra full-information ticks, exploratory "
          "attempts, ticks, errors and signed loss versus greedy per trajectory.\n")
    table("Policy Brier MAE Plan Execute Bytes Extra Explore Ticks Errors Loss", costs)
    print("Mean utility in four 64-request windows by zero-based starting index.\n")
    table("Policy 0 64 512 960", windows)
    print("Shared utility windows by stream and feedback, plus mean labels received.\n")
    detail = []
    for key in data["groups"]:
        b = [a["result"]["Shared"]["metrics"] for a in rows if "/".join(a["cell"][1:]) == key]
        detail.append([key, *map(mean, zip(*(a["windows"] for a in b))), mean(a["labels"] for a in b)])
    table("Stream/feedback 0 64 512 960 Labels", detail)


def reuse(data):
    print("### Paired results\n")
    print("Median cached/fresh time ratios and gate codes A accepted, R rejected, "
          "I inconclusive. Last column gives estimated repeat break-even requests "
          "in policy order. Dash means outside the repeat design.\n")
    methods = ["Exact", "Structure", "Incremental", "Adaptive"]
    paired = []
    for k in data["groups"]:
        if k.endswith("Exact"):
            prefix = k.rsplit("/", 1)[0]
            groups = [data["groups"][prefix + "/" + m] for m in methods]
            paired.append([prefix, *[f"{median(g['ratios']):.3f}{g['verdict'][0].upper()}"
                                     for g in groups],
                           "/".join(str(g["break_even"]) for g in groups)
                           if prefix.startswith("repeat") else "-"])
    table("Profile/N/D Exact Structure Incremental Adaptive Break-even", paired)
    print("### By profile\n")
    print("Medians of trajectory ns/request and requests/s, peak bytes, mean utility/request, "
          "coverage and mean counts per 1024 requests. Differences compare choices to fresh.\n")
    perf, work = [], []
    for profile in dict.fromkeys(a["cell"][1] for a in data["rows"]):
        for m in ["Fresh", *methods]:
            b = [a["result"][m] for a in data["rows"] if a["cell"][1] == profile]
            def avg(k):
                return mean(v["metrics"][k] for v in b)
            name = profile + "/" + m
            perf.append([name, median(v["ns_per_request"] for v in b),
                         round(median(v["throughput"] for v in b)),
                         max(v["metrics"]["bytes"] for v in b), avg("utility")/1024,
                         mean(v["coverage"] for v in b), avg("correct"), avg("wrong"),
                         avg("differences")])
            work.append([name, avg("plans")/1024, avg("structural_hits")/avg("candidates"),
                         avg("score_hits")/avg("admitted"),
                         *map(avg, ("structural_hits", "score_hits", "replans", "changed",
                                    "refreshed", "deferred", "evictions"))])
    table("Profile/policy ns Req/s Bytes U Coverage Correct Wrong Different", perf)
    print("Pooled plan, admission and score hit fractions. Mean avoided checks and estimates, "
          "replans, changed slots, refresh events, deferred scores and evictions per trajectory.\n")
    table("Profile/policy Plan Admission Score Checks Estimates Replans Changed Refresh Deferred Evict", work)


if __name__ == "__main__":
    stage = sys.argv[1]
    result = control(stage, "report")
    with open(result["directory"] + "/report.json", encoding="utf8") as f:
        (utility if stage == "m3.2.1" else reuse)(json.load(f))
