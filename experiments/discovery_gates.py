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
