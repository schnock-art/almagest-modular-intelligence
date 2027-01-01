"""Round 030 reduction. Paired blocks are the only inference units."""
from collections import defaultdict
from math import comb
from statistics import mean
import random
from i5_plan import CHANNELS, POLICIES, world, forecasts, reference
from i5_tasks import ROUTES


def block(plan,data):
    seed,held,n = plan
    obs = defaultdict(list)
    def add(k,v):
        obs[k].append(v)
    times = defaultdict(int)
    for a,r in data["real"]:
        times[a] += r["total"]
        for key in ("select","wall","bytes","total"):
            add("real/"+a+"/"+key,r[key])
        for name,v in zip("discovery binding registration validation execution".split(),r.get("stages",[])):
            add("real/"+a+"/"+name,v)
        add("real/"+a+"/extra",sum(r["extra"]))
    for a,r in data["check"]:
        for k in ("wall","bind","execution","prep","ops"):
            add("opaque/"+str(a)+"/"+k,r[k])
    add("deployment/setup",data["setup"])
    add("deployment/cpu_seconds",data["cpu"])
    if data["peak"] is not None:
        add("deployment/peak_bytes",data["peak"])
    for i in range(n):
        for c in CHANNELS:
            jobs,revs,model = world(seed*100+i,held,c)
            best = reference(jobs,revs)
            group = data["sim"][str(i)+c]
            add(c+"/oracle",int(best<=28))
            for h,*scores in forecasts(jobs,revs,model):
                for k,v in zip(["brier","log","bias","survival_brier"],scores):
                    add(f"{c}/h{h}/{k}",v)
            for p in POLICIES:
                row = group[p]
                trace = row["trace"]
                done = int(len(trace)==8)
                prefix = c+"/"+p
                add(prefix,done)
                add(prefix+"/coverage",len(trace)/8)
                add(prefix+"/ticks",trace[-1][1])
                add(prefix+"/regret",int(best<=28)-done)
                add(prefix+"/failed_ns",row["ns"]*(1-done))
                for k,v in row.items():
                    if k!="trace":
                        add(prefix+"/"+k,v)
            for p in ("one","two","four","adaptive","stop"):
                delta = int(len(group["eight"]["trace"])==8)-int(len(group[p]["trace"])==8)
                add(c+"/"+p+"/missed",int(delta>0))
                add(c+"/"+p+"/saved",int(delta<0))
        mem,rel,mt,rt,menu = data["probes"][i]
        for action,price,reward in menu:
            add("options/"+action+"/cost",price)
            add("options/"+action+"/net",reward-price)
        add("retention_suite_ns",mt)
        add("investigation_suite_ns",rt)
        for name,values in mem["rows"].items():
            for panel,v in zip(["known","operation","future","future_xor","withheld","location","both"],values):
                add("memory/"+name+"/"+panel,v)
        for pair in mem["development"]:
            for k,v in pair.items():
                add("school/"+k,v)
        for domain,fault,spread,valid,query,needed,results in rel:
            add("queries",int(query))
            add("unnecessary_queries",int(query and not needed))
            add("exhaustive_unnecessary",int(not needed))

            for a,answer in results.items():
                add(a+"/coverage",int(answer is not None))
                add(a+"/decision",int(answer==valid))
                if valid:
                    add(a+"/valid",int(answer is True))
                    if fault=="distractor" and not spread:
                        add(a+"/extra",int(answer is True))
                else:
                    add(a+"/invalid",int(answer is True))
    b = {k:mean(v) for k,v in obs.items()}
    b.update({"time/"+a:times[a] for a in ROUTES})
    b["H1"] = b["exact/eight"]-b["exact/net"]
    b["H2"] = b["memory/good/anticipate/future"]-b["memory/good/present/future"]
    b["H3"] = b["purpose/valid"]-b["inferred/valid"]
    b["H4"] = 1-times["adaptive"]/times["compiled"]
    b["D"] = b["school/matched"]-b["school/exchanged"]
    return b


def forecast(b):
    d = b["D"]
    return dict(F01=100*b["exact/eight"],F02=100*(b["exact/eight"]-b["exact/greedy"]),
        F03=100*b["H1"],F04=100*(b["exact/eight"]-b["exact/four"]),
        F05=100*(b["exact/eight"]-b["wrong/eight"]),F06=100*b["H2"],
        F07=100*(b["memory/good/anticipate/future"]-b["memory/bad/anticipate/future"]),
        F08=100*b["purpose/extra"],F09=100*b["purpose/invalid"],
        F10=100*(1-b["time/adaptive"]/b["time/compiled"]),F11=100*d,
        F12=100*b["school/equal_gap"]/abs(d) if abs(d)>=.05 else None)


def summarize(rows,profile):
    blocks = [block(*row) for row in rows]
    n = len(blocks)
    stats = {k:mean(b[k] for b in blocks) for k in blocks[0]}
    rng = random.Random(30030)
    decisions = {}
    for h in ["H1","H2","H3","H4","D"]:
        wins = sum(b[h]>.05 for b in blocks)
        p = sum(comb(n,i) for i in range(wins,n+1))/2**n
        def effect(group):
            if h=="H4":
                return 1-sum(b["time/adaptive"] for b in group)/sum(b["time/compiled"] for b in group)
            return mean(b[h] for b in group)
        boot = sorted(effect(rng.choices(blocks,k=n)) for _ in range(2000))
        gate = (h!="H3" or stats["purpose/invalid"]<=stats["inferred/invalid"]) and (
            h!="D" or forecast(stats)["F12"]==0)
        decisions[h] = dict(effect=effect(blocks),wins=wins,p=p,interval=[boot[49],boot[1949]],
            supported=(p<=.01 and gate and effect(blocks)>.05) if profile=="Comprehensive" else None)
    count = sum(data["verified"] for _,data in rows)
    # Any disagreement or refusal in the eligible resident panel aborts verification.
    return dict(errors={},unsafe=0,blocks=n,forecast=forecast(stats),metrics=stats,
                decisions=decisions,verified_windows_per_route=count,quality=count/(12*n),coverage=count/(12*n))
