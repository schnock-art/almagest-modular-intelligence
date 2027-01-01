"""One capability slot. Only forecasts and current observations cross this interface."""
from functools import lru_cache
from time import perf_counter_ns as clock
from math import log
import random

DEPTHS = {"one":1, "two":2, "four":4, "eight":8}
SIMPLE = ["greedy","fixed","break","ev","history","net"]
POLICIES = SIMPLE + list(DEPTHS) + ["adaptive","stop","open"]
CHANNELS = "exact wrong stochastic estimated gradual abrupt recurring hidden validity noisy mild severe".split()


def choices(slot, job):
    yield "direct", 5, slot
    if slot == job:
        yield "retrieve", 1, slot
    if slot < 0:
        yield "repair", 4 if slot == -job else 8, -slot
    for target in (1,2):
        if abs(slot) != target:
            yield "acquire"+str(target), (1 if slot == job else 5)+4, -target


def distribution(p, r, slot):
    for job, weight in ((1,p),(2,1-p)):
        if weight:
            if slot > 0 and r:
                yield weight*r, -slot, job
            if slot <= 0 or r < 1:
                yield weight*(1-r if slot > 0 else 1), slot, job


def search(slot, job, model, depth, stats):
    @lru_cache(None)
    def solve(i, s, j):
        best, pick = 1000, None
        for action, fee, after in choices(s,j):
            stats["edges"] += 1
            if fee >= best:
                stats["pruned"] += 1
                continue
            if i+1 < depth:
                fee += sum(w*solve(i+1,u,v)[0] for w,u,v in distribution(*model[i],after))
            if fee < best:
                best,pick = fee,action
        return best,pick
    value, action = solve(0,slot,job)
    info = solve.cache_info()
    stats["states"] += info.misses
    stats["hits"] += info.hits
    solve.cache_clear()
    return value,action


def decide(policy, slot, job, forecast, past, stats):
    start = clock()
    cheap = "retrieve" if slot == job else "direct"
    count = len(forecast)
    if policy == "history":
        p = (past.count(1)+1)/(len(past)+2)
        forecast = [(p,0)]*count
    if policy in SIMPLE:
        if policy == "net":
            # Compare one investment with keeping the incumbent. No future switching.
            def value(t):
                return 4*sum(p if t==1 else 1-p for p,_ in forecast) if t>0 else 0
            gains = {cheap:value(slot)}
            if slot<0:
                gains["repair"] = value(-slot)-3+4*(job==-slot)
            for t in (1,2):
                if abs(slot)!=t:
                    gains["acquire"+str(t)] = value(t)-7
            return max(gains,key=gains.get)
        if policy == "greedy":
            return cheap
        target = job if policy != "fixed" else 1
        uses = sum(p if target == 1 else 1-p for p,_ in forecast)
        if policy == "ev" and slot >= 0:
            target = 1 if sum(p for p,_ in forecast)>=count/2 else 2
            uses = sum(p if target == 1 else 1-p for p,_ in forecast)
        elif policy == "ev":
            target = -slot
            if target==job or any((p if target==1 else 1-p)>.5 for p,_ in forecast):
                return "repair"
            return cheap
        if policy == "break":
            uses = count
        if slot == -target and (uses+1)*4 > 3:
            return "repair"
        if abs(slot) != target and uses*4 > 7:
            return "acquire"+str(target)
        return cheap
    depth = min(DEPTHS.get(policy,8),count+1)
    if policy == "adaptive":
        if count < 2 or (slot == job and all((p == (job == 1) and not r) for p,r in forecast)):
            depth = 1
        elif count < 4 or sum(min(p,1-p)+r for p,r in forecast) > 1:
            depth = min(4,count+1)
    stats["estimate_ns"] += clock()-start
    start = clock()
    if policy == "stop" and depth > 4:
        _,a = search(slot,job,forecast,2,stats)
        _,b = search(slot,job,forecast,4,stats)
        if a == b:
            stats["stops"] += 1
            stats["search_ns"] += clock()-start
            return b
    _, action = search(slot,job,forecast,depth,stats)
    stats["depth"] += depth
    stats["search_ns"] += clock()-start
    return action


def world(seed, held, channel):
    rng = random.Random(seed)
    # Public seasonal parameters are specified before the independent draws.
    base = rng.randrange(2)
    pivot = rng.randint(2,6)
    shape = rng.choice(([0,0,1,0,1,1,1,1],[0,1,0,0,1,0,0,0],
                        [0,1,1,1,1,1,1,1],[0]*8) if held else
                       ([int(i>=pivot) for i in range(8)],[0,0,0,0,0,0,0,1]))
    public = [float(base ^ x) for x in shape]
    truth = public[:]
    risk = [0.]*8
    seen = public[:]
    hazard = risk[:]
    if channel in ("mild","severe"):
        # Independent revision channel. Repeated survival errors compound.
        risk = [.15]*8
        hazard = [.25 if channel=="mild" else .65]*8
    elif channel == "wrong":
        seen = [1-p for p in public]
    elif channel in ("estimated","stochastic","noisy"):
        truth = [.15+.7*p for p in public]
        seen = truth[:] if channel == "stochastic" else [.05+.9*p for p in public]
        if channel == "noisy":
            seen = [1-p if rng.random()<.3 else p for p in seen]
        if channel == "estimated":
            seen = [(1+sum(rng.random()<p for _ in range(6)))/8 for p in truth]
        if channel == "stochastic":
            risk = hazard = [.1]*8
    elif channel == "gradual":
        truth = [abs(base-i/7) for i in range(8)]
        seen = [float(base)]*8
    elif channel in ("abrupt","hidden","recurring"):
        truth = [float(base ^ (i>=pivot if channel!="recurring" else (i//2)%2)) for i in range(8)]
        seen = [float(base)]*8
        if channel == "hidden":
            risk[pivot] = 1.
    elif channel == "validity":
        risk[pivot] = 1.
    jobs = [1 if rng.random()<p else 2 for p in truth]
    revisions = [rng.random()<r for r in risk]
    return jobs,revisions,list(zip(seen,hazard))


def reference(jobs, revisions):
    # Independent shortest-path frontier. Positive ready, negative stale.
    costs = {0:0}
    for job, changed in zip(jobs,revisions):
        nxt = {}
        for state,spent in costs.items():
            s = -abs(state) if changed else state
            use = 1 if s == job else 5
            for t in range(-2,3):
                if t == s:
                    price = use
                elif t < 0 and abs(s) != -t:
                    price = use+4
                elif t > 0 and t == -s:
                    price = 3+(1 if t == job else 5)
                else:
                    continue
                nxt[t] = min(nxt.get(t,1000),spent+price)
        costs = nxt
    return min(costs.values())


def episode(policy, jobs, revisions, model, budget=28):
    stats = dict(edges=0,pruned=0,states=0,hits=0,depth=0,stops=0,estimate_ns=0,search_ns=0)
    trace = []
    stats.update(fallback_ns=0,representation_ns=0,replans=0)
    slot = spent = 0
    start = clock()
    frozen = []
    if policy == "open":
        s = 0
        for i,(p,r) in enumerate(model):
            j = jobs[0] if not i else 1 if p>=.5 else 2
            a = decide("eight",s,j,model[i+1:],[],stats)
            frozen.append(a)
            s = next(t for x,_,t in choices(s,j) if x==a)
    for i,j in enumerate(jobs):
        if revisions[i]:
            slot = -abs(slot)
        t = clock()
        options = {a:(c,s) for a,c,s in choices(slot,j)}
        stats["representation_ns"] += clock()-t
        stats["replans"] += int(i>0 and policy in ("two","four","eight","adaptive","stop"))
        action = frozen[i] if frozen else decide(policy,slot,j,model[i+1:],jobs[:i],stats)
        if action not in options or spent+options[action][0]>budget:
            t = clock()
            action = min(options,key=lambda x:options[x][0])
            stats["fallback_ns"] += clock()-t
        cost,after = options[action]
        if spent+cost>budget:
            break
        spent += cost
        slot = after
        trace.append([action,spent,slot])
    return dict(trace=trace,ns=clock()-start,**stats)


def forecasts(jobs,revisions,model):
    scores = []
    for h in range(1,8):
        for start in range(8-h):
            p,_ = model[start+h]
            y = int(jobs[start+h]==1)
            q = 1.
            for _,r in model[start+1:start+h+1]:
                q *= 1-r
            survives = int(not any(revisions[start+1:start+h+1]))
            scores.append((h,(p-y)**2,-log(max(1e-9,p if y else 1-p)),p-y,(q-survives)**2))
    return scores
