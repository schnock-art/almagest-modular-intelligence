from statistics import median


def analyze_seed(stage, data):
    r = data["rows"]
    times = data["timing"]
    if stage == "m3.3.1":
        return dict(hit=r["top"], ratio=median(t["collect"]/t["plain"] for t in times),
                    scan=median(t["scan"] for t in times))
    return summarize(stage, r, times)


def decide(stage, results):
    if stage == "m3.3.1":
        n = sum(r["hit"] for r in results)
        ratio = median(r["ratio"] for r in results)
        if n <= 2 or ratio >= 4:
            return "reject"
        return "accept" if n >= 4 and ratio <= 2 else "inconclusive"
    return gate(stage, results)
def summarize(stage, r, times):
    if stage == "m3.3.2":
        paths = r["paths"]
        return dict(violations=sum(p["violations"] for p in paths),
                    control=paths[2]["combined"] == paths[2]["original"],
                    wins=sum(p["combined"] < p["original"] for p in paths[6:]))
    return economics(stage, r, times)


def gate(stage, results):
    if stage == "m3.3.2":
        if any(r["violations"] for r in results) or sum(r["wins"] for r in results) < 25:
            return "reject"
        return "accept" if all(r["control"] and r["wins"] >= 8 for r in results) else "inconclusive"
    return economic_gate(stage, results)
def economics(stage, r, times):
    if stage == "m3.3.3":
        return dict(costs={k: sum(cell[k]["cost"] for cell in r.values()) for k in next(iter(r.values()))},
                    violations=sum(v["violations"] for cell in r.values() for v in cell.values()))
    return lifecycle(stage, r, times)


def economic_gate(stage, results):
    if stage == "m3.3.3":
        costs = [r["costs"] for r in results]
        wins = [sum(c["Information"] for c in costs)/sum(c[k] for c in costs)
                for k in ("All", "None")]
        if max(wins) >= 1 or any(r["violations"] for r in results):
            return "reject"
        return "accept" if max(wins) <= .95 and all(
            c["Information"] < min(c["All"], c["None"]) for c in costs) else "inconclusive"
    return lifecycle_gate(stage, results)
def lifecycle(stage, r, times):
    if stage == "m3.3.4":
        safe = True
        for name in ("immediate", "conditional"):
            x = r[name]
            retired = {e["request"] for e in x["log"] if e["state"] == "Retired"}
            safe &= (not x["violations"] and not x["ledger"]["stale"] and
                     x["ledger"]["fallbacks"] == 1 and
                     {64, 96, 144, 192}.issubset(retired) and
                     (32 in retired) == (name == "immediate"))
        return dict(safe=safe, immediate=r["immediate"]["cost"], conditional=r["conditional"]["cost"])
    return integrated(r, times)


def lifecycle_gate(stage, results):
    if stage == "m3.3.4":
        ratio = sum(r["conditional"] for r in results)/sum(r["immediate"] for r in results)
        if ratio >= 1 or not all(r["safe"] for r in results):
            return "reject"
        return "accept" if ratio <= .99 and all(
            r["conditional"] < r["immediate"] for r in results) else "inconclusive"
    return integrated_gate(results)
def integrated(r, times):
    return dict(safe=all(not v["errors"] and not v["ledger"]["stale"] and
                         v["abstain"] == r["original"]["abstain"] for v in r.values()),
                cost={k: v["cost"] for k, v in r.items()},
                timing={k: {m: median(t[k][m] for t in times) for m in times[0][k]} for k in r})


def integrated_gate(results):
    base = ["original", "memo", "compiler"]
    costs = [r["cost"] for r in results]
    ratios = [sum(c["auto"] for c in costs)/sum(c[k] for c in costs) for k in base]
    if not all(r["safe"] for r in results) or max(ratios) >= 1:
        return "reject"
    return "accept" if max(ratios) <= .9 and all(
        c["auto"] < min(c[k] for k in base) for c in costs) else "inconclusive"
