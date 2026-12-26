"""Exploratory checks after confirmation. Reuse observations, do not acquire more."""
from collections import Counter
from statistics import mean
from time import perf_counter_ns as clock
from e41_online import PROFILES, Profile


def paid(x,method):
    # Refresh is paid AFTER service and can affect only later choices.
    t0=clock()
    model=Profile(method,x["rows"][0][0][0])
    cost=0.
    chosen=False
    trials=0
    for t,(trial,actual,valid) in enumerate(x["rows"]):
        charged=actual[int(chosen and valid)]
        cost+=x["reuse"]*charged
        triggered=model.update(charged)
        if (t==0 or triggered) and trials<x["budget"]:
            trials+=1
            cost+=sum(trial)
            chosen=valid and trial[1]<.95*trial[0]
    return cost+(clock()-t0),trials


def sensitivity(d,local):
    unique=set()
    result=Counter()
    switches=0
    for g in d["q"]:
        for i,r in enumerate(g):
            spec=r["spec"]
            key=tuple(spec["calls"].items()),spec["width"],spec["level"],spec["alt"],spec["split"]
            if i<10:
                switches+=int(local(r)[1][0]!=local(g[i+10])[1][0])
            if key in unique:
                continue
            unique.add(key)
            ref=local(r)[0]
            result["resolved"]+=bool(ref)
            result["called"]+=bool(ref and r["call"])
            result["correct"]+=bool(ref and r["call"]==ref)
    by_policy={}
    for p in PROFILES:
        costs=[paid(x,p) for x in d["lives"]]
        by_policy[p]=dict(trials=sum(n for _,n in costs),
            saving=mean(1-c/x["rules"]["never"]["total"] for (c,_),x in zip(costs,d["lives"])),
            total_s=sum(c for c,_ in costs)/1e9)
    return dict(distinct=result,different_top_pairs=switches,paid=by_policy)
