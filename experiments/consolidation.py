"""Paired decision rules. No evaluator information is available to dispatch."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean


def summarize(item):
    stage, x = item
    if stage == "m3.5.5-transfer":
        return dict(mae=[mean(v["mae"] for v in x[str(w)]) for w in (3,4,5)],
                    primary=sum(v["changes"][0] for a in x.values() for v in a),
                    rollback=sum(v["rollback"] for a in x.values() for v in a))
    if stage == "m3.5.0":
        matrix = x["matrix"]
        return dict(errors=sum(matrix[3][1:3]), counter=sum(matrix[0][1:3]))
    if stage == "m3.5.1":
        return {m: [v[m]["hit"]/8 for v in x["cells"].values()] for m in ("cost", "frequency")} | {
            "stable": x["cells"]["stable"]["cost"]["hit"]/8}
    if stage == "m3.5.2":
        return dict(errors=x["errors"] + abs(80-x["checks"]), saved=x["calls"][0]-x["calls"][1])
    if stage == "m3.5.3":
        return dict(errors=x["errors"], gain=1-x["costs"][3]/x["costs"][0])
    return later(stage, x)


def evaluate(stage, data):
    if len(data) != 5 or len({s["seed"] for s in data}) != 5:
        raise ValueError("expected five independent seeds")
    with ProcessPoolExecutor(max_workers=3) as pool:
        s = list(pool.map(summarize, [(stage, d["rows"]) for d in data]))
    if stage == "m3.5.5-transfer":
        mae = list(map(mean, zip(*(v["mae"] for v in s))))
        return (max(mae) < .5 and not any(v["primary"] for v in s),
                mean(mae) >= .5 or any(v["rollback"] for v in s), s)
    if stage == "m3.5.0":
        return all(v["counter"] for v in s), any(v["errors"] for v in s), s
    if stage == "m3.5.1":
        diff = mean(mean(v["cost"])-mean(v["frequency"]) for v in s)
        return diff > 0 and min(v["stable"] for v in s) >= .75, diff <= 0, s
    if stage == "m3.5.2":
        return all(v["saved"] > 0 for v in s), any(v["errors"] for v in s), s
    if stage == "m3.5.3":
        gain = mean(v["gain"] for v in s)
        return gain >= .25, gain <= 0 or any(v["errors"] for v in s), s
    return decide(stage, s)
def later(stage, x):
    if stage == "m3.5.4":
        from statistics import median
        t, d = x["teacher"], x["distilled"]
        losses = [(d[key]["errors"][j]-t[key]["errors"][j])/512
                  for key in ("normal", "shift") for j in range(2)]
        rare = (d["normal"]["rare_errors"]-t["normal"]["rare_errors"])/t["normal"]["rare"]
        gap = max(abs(d[k]["abstain"]-t[k]["abstain"])/512 for k in ("normal", "shift"))
        return dict(losses=losses, rare=rare, gap=gap, smaller=d["params"] < t["params"],
                    faster=median(d["normal"]["ns"]) < median(t["normal"]["ns"]))
    if stage == "m3.5.5":
        rows = [v for cases in x.values() for v in cases.values()]
        return dict(local=sum(int(n > 0) for v in rows for n in v["local"]["changes"]),
                    output=sum(int(n > 0) for v in rows for n in v["output"]["changes"]),
                    silent=sum(not v["local"]["conflict_refused"] for v in rows))
    return recursive(stage, x)


def decide(stage, s):
    if stage == "m3.5.4":
        ok = all(max(v["losses"]) <= .02 and v["rare"] <= .05 and v["gap"] <= .02
                 and v["smaller"] and v["faster"] for v in s)
        return ok, max(map(mean, zip(*(v["losses"] for v in s)))) > .1, s
    if stage == "m3.5.5":
        losses = sum(v["local"] for v in s)
        return (losses <= .05*360 and losses < sum(v["output"] for v in s),
                losses > .2*360 or any(v["silent"] for v in s), s)
    return recursive_gate(stage, s)
def recursive(stage, x):
    if stage == "m3.5.6":
        return dict(gain=x["economic"]["success"]-x["flat"]["success"],
                    vs_manual=x["economic"]["success"]-x["manual"]["success"],
                    errors=sum(v["errors"] for v in x.values()))
    if stage == "m3.5.7":
        h, i = x["hysteresis"], x["immediate"]
        return dict(gain=i["cost"]-h["cost"], churn=i["churn"]-h["churn"],
                    unsafe=h["errors"] > x["flat"]["errors"] or h["incompatible"] > 0)
    return organization(stage, x)


def recursive_gate(stage, s):
    if stage == "m3.5.6":
        gain = mean(v["gain"] for v in s)
        return (gain >= 32 and sum(v["vs_manual"] for v in s) > 0,
                gain <= 0 or any(v["errors"] for v in s), s)
    if stage == "m3.5.7":
        return (sum(v["gain"] for v in s) > 0,
                sum(v["churn"] for v in s) <= 0 or any(v["unsafe"] for v in s), s)
    return organization_gate(stage, s)
def organization(stage, x):
    if stage == "m3.5.8":
        def avg(profile, mode):
            return sum(v["occupancy"][4] for v in x[profile][mode])
        return dict(loss={m: sum(cell["loss"] for p in x.values() for cell in p[m])
                          for m in x["stable"]},
                    errors={m: sum(cell["errors"] for p in x.values() for cell in p[m])
                            for m in x["stable"]},
                    contrast=avg("stable", "adaptive")-avg("fault", "adaptive"))
    return lifecycle(x)


def organization_gate(stage, s):
    if stage == "m3.5.8":
        total = {m: sum(v["loss"][m] for v in s) for m in s[0]["loss"]}
        best = min(total[m] for m in ("flat", "merged", "partial"))
        harm = sum(v["errors"]["adaptive"]-v["errors"]["greedy"] for v in s)
        return (total["adaptive"] <= .9*min(best, total["greedy"]) and
                all(v["contrast"] > 0 for v in s),
                total["adaptive"] >= best or harm > 0, s)
    return lifetime_gate(s)
def lifecycle(x):
    costs = {k: v["loss"] for k, v in x.items() if k != "order"}
    return dict(costs=costs, regret=costs["complete"]-min(costs[k] for k in ("manual","flat","compiler")),
                extra=x["complete"]["errors"]-x["flat"]["errors"])


def lifetime_gate(s):
    ratios = [sum(v["costs"]["complete"] for v in s)/sum(v["costs"][k] for v in s)
              for k in ("flat","manual","compiler")]
    return (max(ratios) <= .90 and all(v["regret"] < 0 for v in s),
            max(ratios) >= 1 or any(v["extra"] > 0 for v in s), s)
