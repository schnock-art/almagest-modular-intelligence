"""Paired decision rules. No evaluator information is available to dispatch."""
from concurrent.futures import ProcessPoolExecutor
from statistics import mean


def summarize(item):
    stage, x = item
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
