"""Round 027, quality-gated paired reductions."""
from collections import defaultdict
from statistics import median
from math import comb


def summarize(rows, profile):
    groups = defaultdict(dict)
    errors = defaultdict(int)
    for row in rows:
        k, a = row["kind"], row["arm"]
        groups[k, row["n"], row["cap"], a][row["seed"]] = row
        if row["errors"]:
            errors[k+"/"+a] += row["errors"]

    def panel(k, a, n=1000):
        data = list(groups[k, n, 4, a].values())
        return data if profile!="Comprehensive" or len(data)==32 else []

    def ratio(x, y):
        return 100*x/y if y else None

    def paired(k, a, b, n=1000, metric="wall"):
        left, right = (groups[k, n, 4, arm] for arm in (a, b))
        if not left or (profile=="Comprehensive" and len(left)!=32) or left.keys() != right.keys():
            return []
        result = []
        for seed, r in left.items():
            c = right[seed]
            if r["errors"] or c["errors"] or r.get("bytes") != c.get("bytes"):
                return []
            result.append((r[metric], c[metric]))
        return result

    def saving(p):
        total = sum(y for x, y in p)
        return 100*(1-sum(x for x, y in p)/total) if total else None

    def pct(rs, key):
        return ratio(sum(r[key] for r in rs), len(rs))

    auto = panel("missing", "auto", 1)
    fixed = panel("missing", "fixed", 1)
    f1 = pct(auto, "verified")
    f2 = f1-pct(fixed, "verified") if auto and fixed else None
    simple = groups["missing", 1, 4, "simple"]
    good = [(r["prep"], simple[r["seed"]]["prep"]) for r in auto
            if r["verified"] and r["seed"] in simple and simple[r["seed"]]["verified"]] if len(simple)==len(auto) else []
    base = median(y for x, y in good) if good else 0
    repair = panel("revision", "repair", 1)
    rare = panel("rare", "validated")
    pairs = [paired("stable", "selective", "resident"),
             paired("cheap", "selective", "resident"),
             paired("mixed", "selective", "lru"),
             paired("mixed", "selective", WINNER),
             paired("recurring", "validated", "original"),
             paired("revision", "repair", "full", 1, "repair")]
    unit, outside = panel("unit", "auto", 1), panel("outside", "auto", 1)
    values = [f1, f2, pct(unit+outside, "admitted") if unit and outside else None,
              100*(median(x for x, y in good)/base-1) if base else None,
              *map(saving, pairs[:5]),
              ratio(sum(r["preserved"] for r in repair), sum(r["eligible"] for r in repair)),
              saving(pairs[5]), ratio(sum(r["wrong"] for r in rare), sum(r["rare"] for r in rare))]
    totals = {}
    for key, group in groups.items():
        if not group:
            continue
        rs = list(group.values())
        out = {field: sum(r[field] for r in rs) for field in
               "wall rpc fresh prep hits exam_hits retained prefix learned existing fallback evictions displaced ideal_hits rejects compiled repair errors".split()
               if field in rs[0]}
        out["blocks"] = len(rs)
        out["bytes"] = max(r.get("bytes", 0) for r in rs)
        out["stages"] = list(map(sum, zip(*(r.get("stages", []) for r in rs))))
        totals["/".join(map(str, key))] = out
    fixed_by_seed = {f["seed"]: f for f in fixed}
    contrasts = [[(r["verified"], fixed_by_seed[r["seed"]]["verified"])
                  for r in auto if r["seed"] in fixed_by_seed],
                 pairs[3], pairs[4], pairs[5]]
    decisions = []
    if profile == "Comprehensive":
        for i, p in enumerate(contrasts):
            wins = (sum(x and not y for x, y in p) if not i
                    else sum(100*x < (90 if i == 3 else 95)*y for x, y in p))
            prob = sum(comb(len(p), j) for j in range(wins, len(p)+1))/2**len(p)
            decisions.append(dict(wins=wins, blocks=len(p), p=prob,
                                  supported=len(p)==32 and prob <= .0125 and
                                  not any(v for k, v in errors.items() if not k.endswith("/aggressive"))))
    crossings = {}
    for k, a, b in [("stable", "selective", "resident"), ("cheap", "selective", "resident"),
                    ("mixed", "selective", WINNER), ("recurring", "validated", "original")]:
        crossings[k] = {str(n): saving(paired(k, a, b, n)) for n in (1,10,100,1000,10000)}
    return dict(profile=profile, matched_preparation=len(good), errors=dict(errors), totals=totals, decisions=decisions,
                savings=crossings, first_positive={k:next((n for n,v in series.items()
                if v is not None and v>0),None) for k,series in crossings.items()},
                forecast={f"F{i:02}": v for i,v in enumerate(values,1)}
                if profile == "Comprehensive" else None)


WINNER = "cost"
