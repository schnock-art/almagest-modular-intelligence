"""Evaluate hidden service outcomes after replay, never passed to the R1 worker."""
import json
from statistics import mean,median
import numpy as np
from m314_store import atomic,encode,read,digest
from r1 import POLICIES,SCENARIOS


def score(row,p):
    r=row["policies"][p]
    total=r["ns"]
    paid=wasted=wrong=missed=late=useful=oracle=hits=evictions=0
    discovery=None
    for i,(s,action) in enumerate(zip(row["steps"],r["actions"],strict=True)):
        why,on,charge,evict,_=action
        a,b=s["service"]
        base=a*s["demand"]
        alt=b*s["demand"]+s["setup"]
        best=s["valid"] and alt<base
        oracle+=alt if best else base
        total+=charge+(alt if on else base)
        if on and not s["valid"]:raise ValueError("unsafe choice")
        paid+=charge
        wasted+=charge if not on else 0
        wrong+=int(on and not best)
        missed+=int(best and not on)
        evictions+=evict
        hits+=int(why in ("cached conclusion","reprice evidence"))
        if i>=row["change"] and best:
            useful+=1
            late+=int(not on)
            if on and discovery is None:discovery=i-row["change"]
    return dict(ns=total,paid=paid,rejected=wasted,wrong=wrong,missed=missed,
                hits=hits,evictions=evictions,oracle=oracle,late=late,useful=useful,delay=discovery)


def interval(values,primary=False):
    vals=np.array(values).reshape(32,-1).mean(axis=1)
    draws=vals[np.random.default_rng(94600).integers(0,32,(4000,32))].mean(axis=1)
    alpha=.025/3 if primary else .025
    return [mean(vals),*np.quantile(draws,[alpha,1-alpha])]


def reduce(d):
    rows=[x for g in d["groups"] for x in g["rows"]]
    scores={p:[score(x,p) for x in rows] for p in POLICIES}
    def delta(control,treatment):
        return [1-b["ns"]/a["ns"] for a,b in zip(scores[control],scores[treatment],strict=True)]
    silent=range(6,len(rows),10)
    miss=[(scores["summary"][i]["late"]-scores["bounded"][i]["late"])/
          max(1,scores["summary"][i]["useful"]) for i in silent]
    results=dict(h1=interval(delta("recompute","summary"),True),
                 h2=interval(delta("conditions","summary"),True),h3=interval(miss,True))
    results["policies"]={}
    for p,items in scores.items():
        raw=[r["policies"][p] for r in rows]
        saving=delta("recompute",p)
        def seconds(k):
            return sum(x[k] for x in items)/1e9
        discovery=[items[i]["delay"] for i in silent if items[i]["delay"] is not None]
        results["policies"][p]=dict(total=seconds("ns"),probe=seconds("paid"),rejected=seconds("rejected"),
            regret=seconds("ns")-seconds("oracle"),saving=interval(saving),
            p05=float(np.quantile(saving,.05)),worst=min(saving),peak=mean(r["peak"] for r in raw),
            hits=sum(x["hits"] for x in items),evicted=sum(x["evictions"] for x in items),
            wrong=sum(x["wrong"] for x in items),missed=sum(x["missed"] for x in items),
            decisions_us=median(r["ns"] for r in raw)/1000,restart_us=median(r["restart_ns"] for r in raw)/1000,
            trials=sum(bool(a[2]) for r in raw for a in r["actions"]),
            silent_found=len(discovery),delay=mean(discovery) if discovery else None,
            by_case={case:sum(x["ns"] for x in items[i::10])/1e9 for i,case in enumerate(SCENARIOS)})
    results["windows"]={}
    for p,r in d["windows"].items():
        n=r["count"]
        results["windows"][p]=dict(us=r["ns"]/1000/n,cpu_us=r["cpu_s"]*1e6/n,
                                mj=(r["hi"]-r["lo"])*3.6e-6/n if r["hi"]>r["lo"] else None)
    results["scaling"]=d["scaling"]
    return results


def trace(row,p):
    actions=row["policies"][p]["actions"]
    memory={}
    events=[]
    for i,(s,(why,on,cost,evicted,size)) in enumerate(zip(row["steps"],actions,strict=True)):
        key=(s["work"],s["rev"],s["host"])
        if p=="decision":key="advice"
        if p=="identity":key=s["work"]
        if p=="exact":key=(*key,s["setup"],s["demand"])
        if cost:memory[key]=i
        t=memory.get(key)
        evidence=row["steps"][t] if t is not None else None
        a,b=s["service"]
        benefit=(a-b)*s["demand"]-s["setup"]
        event=dict(epoch=i,why=why,source_epoch=t,work=s["work"],rev=s["rev"],host=s["host"],
                   demand=s["demand"],setup=s["setup"],active=on,paid_ns=cost,eviction=evicted,
                   encoded_bytes=size,realised_net_before_overhead_ns=(benefit if on else 0)-cost)
        if evidence:
            base,alt=evidence["probe"]
            event.update(evaluator_probe=[base,alt],forecast_per_job_ns=base-alt,
                         break_even=s["setup"]//(base-alt)+1 if base>alt else None,
                         source_reason="protected" if not evidence["valid"] else "slower" if alt>=base else
                         "setup" if (base-alt)*evidence["demand"]<=evidence["setup"] else "pays")
        events.append(event)
    return dict(events=events,score=score(row,p),recompute=score(row,"recompute"))


def report(path,a):
    blob=(path/"raw.json").read_bytes()
    d=json.loads(blob)
    key=digest(encode(d["meta"]))
    for k,x in [(str(i),g) for i,g in enumerate(d["groups"])]+[("physical",d["windows"])]+[
            ("scale"+str(r["metrics"]["n"]),r) for r in d["scaling"]]:
        if read(path/(k+".bin"),key+k)!=x:raise ValueError(k)
    if a.action=="trace":
        if not 0<=a.index<320:raise ValueError("index 0..319")
        print(json.dumps(trace(d["groups"][a.index//10]["rows"][a.index%10],a.policy)))
        return
    result=reduce(d)
    result["digest"]=digest(blob)
    atomic(path/"review.json",json.dumps(result,allow_nan=False,indent=2).encode()+b"\n")
    print({k:result[k] for k in ["h1","h2","h3","windows"]})
    for k,r in result["policies"].items():
        print(k,*(round(r[v],3) if r[v]!=None else None for v in
                    "total probe rejected trials peak hits wrong missed decisions_us restart_us silent_found delay".split()),
              round(r["saving"][0],3),round(r["worst"],3),round(r["by_case"]["silent"],3))
