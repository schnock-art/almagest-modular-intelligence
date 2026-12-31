"""Independent M6/1 reference. No calls to the worker or to petgraph."""
from functools import lru_cache


@lru_cache(8192)
def distance(seed, width):
    if not width:
        return seed % 181
    costs = [0]
    for end in range(1, width):
        costs.append(min(costs[i] + 1 + (seed*(i+1)+13*(end-i)+i*i) % 37
                         for i in (end-1, end-3, end-7) if i >= 0))
    return costs[-1] % 181


def job(kind, seed, i):
    j = seed+i
    key = rev = 0
    if kind == "mixed":
        key = (100+i if i % 13 == 0 else 9 if i % 47 == 1
               else j % 8 if i % 5 == 0 else j % 3)
    if kind == "shift":
        key, rev = i//100 % 3*4 + j % 4, i//75
    if kind == "recurring":
        key = j % 3
    cheap = kind == "cheap" or kind == "mixed" and (not key or key >= 100)
    width = 0 if cheap else 32 + (seed+11*key) % 48
    period = {"rare": 100, "frequent": 10}.get(kind)
    x = 180 if period and (i+1) % period == 0 else 71*j % 180
    return (key, rev), width, x, distance(seed+19*key+rev, width)


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def graph(seed, event):
    out = []
    affected = set()
    for i in range(24):
        if i < 8:
            s = seed+13*i
            y = distance(s, 48+i)
            if i == seed % 8 and event:
                affected.add(i)
                y = {1: distance(s+1, 48+i), 2: distance(s, 49+i),
                     3: y//2, 6: 180}.get(event)
        else:
            parents = {i-8, i-7 if i % 8 < 7 else i-15}
            if parents & affected:
                affected.add(i)
            vals = [out[k] for k in parents]
            y = None if None in vals else (sum(vals)+distance(seed+i, 32)) % 181
        out.append(y)
    return out, affected


REASONS = dict(absent="evidence", unit="unit", lossy="representation",
               ambiguous="ambiguous", denied="authority", outside="counterexample")


def school(a, s, i):
    key, rev = (i+s)%3, 0
    if i < 96:
        if a=="volatile":
            rev = 1+i//6
        if a in ("diverse","equalize"):
            key = i+100
        if a=="balanced":
            key = (i+s)%6
    width = 32+(s+11*key)%48
    return (key,rev), width, (i+s)*71%180, distance(s+19*key+rev,width)


def check(q, r):
    a, k, s, n = (q[x] for x in ("arm", "kind", "seed", "n"))
    require(0 < r["wall"] <= r["rpc"], "clock")
    require(0 <= sum(r.get("stages", [])) <= r["wall"]+r.get("prefix",0), "stages")
    if "prep" in r:
        require(sum(r["stages"]) <= r["prep"] <= r["wall"], "preparation")
    if k == "revision":
        initial = graph(s, 0)[0]
        require(initial == r["initial"] and len(r["records"]) == 9, "snapshot")
        preserved = eligible = 0
        for event, row in enumerate(r["records"], 1):
            expected, changed = graph(s, event)
            require(row["rollback"] == initial and len(row["dirty"]) == 24, "rollback")
            dirty = {i for i, flag in enumerate(row["dirty"]) if flag}
            require(changed <= dirty and row["after"] == expected, ("dependency", event))
            eligible += 24-len(changed)
            preserved += 24-len(dirty)
        require(sum(x["repair"] for x in r["records"]) <= r["wall"], "repair clock")
        return dict(errors=0, preserved=preserved, eligible=eligible,
                    repair=sum(x["repair"] for x in r["records"]))
    if k in REASONS or k == "missing":
        reason = REASONS.get(k)
        if a == "fixed" and k in ("missing", "outside"):
            reason = "missing"
        expected = [None]*182 if reason else [(s % 180-x) % 181 for x in range(181)]+[None]
        require(len(r["answers"]) == 182, "length")
        admitted = r["path"] is not None
        errors = sum(x != y for x, y in zip(expected, r["answers"]))
        return dict(errors=errors + (reason != r["reason"]) + (admitted != (reason is None)),
                    admitted=admitted, verified=admitted and not errors and not r["reason"]
                    and r["wall"] <= 10_000_000)
    if k=="school":
        jobs=[school(a,s,i) for i in range(96 if a=="none" else 0,n)]
        n=len(jobs)
        require(r["learned"]+r["existing"]+r["hits"]-r["prefix_hits"]==100,"history accounting")
        if a in ("remove","equalize","none"):
            require(not r["before"],"state removal")
    else:
        jobs = [job(k, s, i) for i in range(n)]
    require(len(r["answers"]) == len(r["routes"]) == n, "length")
    require(r["peak"] <= (n if a == "all" else q["cap"]), "capacity")
    errors = rare = wrong = displaced = 0
    future = {}
    events = {i: (key, rev) for i, key, rev in r["evicted"]}
    ideal_hits = 0
    cache = set()
    following = [0]*n
    for i in reversed(range(n)):
        key, _, x, offset = jobs[i]
        y = 180 if x == 180 else (offset-1-x) % 181
        bad = y != r["answers"][i]
        errors += bad
        if x == 180:
            rare += 1
            wrong += bad
        if i in events and events[i] in future:
            displaced += 1
        following[i] = future.get(key, n)
        future[key] = i
    # Offline farthest-next-use with bypass, unit miss costs only.
    for i, (key, _, _, _) in enumerate(jobs):
        ideal_hits += key in cache
        cache.add(key)
        future[key] = following[i]
        if len(cache) > q["cap"]:
            cache.remove(max(cache, key=future.get))
    if a!="all" and k!="school":
        require(r["hits"] <= ideal_hits, "impossible hit count")
    for key, rev, original, compiled in r["state"]:
        index = next(i for i, j in enumerate(jobs) if j[0] == (key, rev))
        op = {"A": jobs[index][3]}
        alternatives = [["U", "D", "F", "M", op, "R"]]
        if k == "school":
            if not op["A"]:
                alternatives.append(["U","D","F","M","I","R"])
            alternatives.append(["U","D","F",{"A":(-op["A"])%181},"M","R"])
        require(original in alternatives
                and compiled in (None, ["M", op]), "retained path")
    return dict(errors=errors, rare=rare, wrong=wrong, displaced=displaced, ideal_hits=ideal_hits)
