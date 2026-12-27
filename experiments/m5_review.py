"""M5 reduction and historical inspection."""
from collections import Counter
from itertools import combinations
import json
from statistics import mean, median

import numpy as np
from m314_store import atomic,digest
from m5_audit import load,require


def summary(blocks,extra,histories):
    results={}
    timing={}
    for kind,arms in blocks[0]["cells"].items():
        results[kind]={}
        timing[kind]={}
        for p in arms:
            runs=[b["cells"][kind][p] for b in blocks]
            ns=np.array([median(r["times"]) for r in runs])
            timing[kind][p]=ns
            results[kind][p]=dict(mean_ns=float(ns.mean()),p95_ns=float(np.quantile(ns,.95)),
                total_ns=float(ns.sum()),stats={k:mean(r["stats"][k] for r in runs) for k in runs[0]["stats"]})
        for p,ns in timing[kind].items():
            saving=1-ns/timing[kind]["never"]
            results[kind][p].update(mean_saving=float(saving.mean()),worst_saving=float(saving.min()))
    refresh={}
    regimes={}
    for k,runs in blocks[0]["scenarios"].items():
        regimes[k]={}
        for p,r in runs.items():
            costs={f:np.array([b["scenarios"][k][p]["cost"][f] for b in blocks]) for f in r["cost"]}
            regimes[k][p]=[float(costs[f].mean()) for f in ("total","missed","probes")]
            acc=refresh.setdefault(p,Counter())
            for f,v in costs.items():
                acc[f]+=v
    stable,mixed=timing["stable"],timing["mixed"]
    c,i,y=[refresh[p] for p in ("context","indefinite","periodic")]
    def retention(kind):
        a=timing[kind]
        return 1-a["adaptive"]/np.minimum.reduce([a[k] for k in ("fifo","lfu","lru")])
    effects=np.stack([1-stable["lru"]/stable["never"],
        1-mixed["threshold"]/np.minimum(mixed["lru"],mixed["never"]),
        (retention("drift")+retention("small"))/2,
        np.minimum((i["missed"]-c["missed"])/i["total"]-.01,1.02-c["total"]/y["total"])],axis=1)
    draws=effects[np.random.default_rng(101999).integers(0,len(blocks),(10000,len(blocks)))].mean(axis=1)
    primary={}
    for j,margin in enumerate([.2,.05,.05,0]):
        lo,hi=np.quantile(draws[:,j],[.00625,.99375])
        primary["H"+str(j+1)]=dict(mean=float(effects[:,j].mean()),low=float(lo),high=float(hi),
            margin=margin,decision="support" if lo>margin else "reject" if hi<margin else "inconclusive")
    phases={}
    for kind in blocks[0]["traces"]:
        events=[r for b in blocks for r in b["traces"][kind]]
        phases[kind]={}
        for event in sorted({x["event"] for x in events}):
            rows=[r["ns"] for r in events if r["event"]==event]
            phases[kind][event]=[len(rows),*np.mean(rows,axis=0).tolist()]
    energy={}
    for k,r in extra["physical"].items():
        n=r["tasks"]
        energy[k]=dict(wall_ns=r["ns"]/n,cpu_ns=r["cpu_s"]*1e9/n,
                       package_uj=(r["hi"]-r["lo"])*.0036/n if r["lo"] and r["hi"]>r["lo"] else None)
    graphs={n:[t/10 for t,_ in runs] for n,_,runs in extra["graphs"]}
    learned=extra["latent"]
    latent=None if not learned else [median(row[0] for _,row in learned),
        *[median(row[1][j][0]/1000 for _,row in learned) for j in range(3)]]
    trajectories={}
    for h in histories:
        for start in range(0,len(h),8):
            subset=h[start:start+8]
            label=subset[0]["env"]+"_"+subset[0]["mode"]
            dest=trajectories.setdefault(label,[])
            for points in zip(*(z["points"] for z in subset),strict=True):
                ids=[set(map(tuple,z["members"])) for z in points]
                types=[{k for _,k in m} for m in ids]
                def overlap(items):
                    return mean(len(a&b)/len(a|b) if a or b else 1 for a,b in combinations(items,2))
                picks=[x["route"] for x in points]
                dest.append([picks[0]!=picks[1],picks[6]!=picks[7],overlap(ids),overlap(types),
                    mean(a!=b for a,b in combinations(picks,2)),mean(len(s) for s in types),
                    *[mean(x[k] for x in points) for k in ("solve","ns","explored","forgotten","bytes")],
                    *[mean(x["choices"][k]/x["t"] for x in points) for k in range(4)]])
    trajectory={k:np.reshape(v,(len(histories),4,-1)).mean(axis=0).tolist() for k,v in trajectories.items()}
    avoided=[]
    for b in blocks:
        prior={}
        value=0
        for x in b["traces"]["stable"]:
            key=x["dependency"]["key"]
            if x["event"]=="hit":
                value+=prior[key]
            else:
                prior[key]=x["ns"][3]
        avoided.append(value)
    return dict(primary=primary,cells=results,phases=phases,metadata_bytes=blocks[0]["memory"],
        stable_prior_build_projection_ns=mean(avoided),
        refresh={p:{k:float(x.mean()) for k,x in costs.items()} for p,costs in refresh.items()},
        regimes=regimes,a3={p:median(b["a3"][p] for b in blocks) for p in blocks[0]["a3"]},
        physical=energy,graphs=graphs,latent=latent,trajectory=trajectory)


def report(path,args):
    data=load(path)
    blocks,_,histories=data
    if args.action=="review":
        result=summary(*data)
        result["manifest"]=digest((path/"manifest.json").read_bytes())
        if (path/"audit.json").exists():
            result["audit"]=json.loads((path/"audit.json").read_bytes())
            require(np.allclose([x["mean"] for x in result["primary"].values()],result["audit"]["means"]))
        atomic(path/"summary.json",(json.dumps(result,indent=2,allow_nan=False)+"\n").encode())
        print(result["primary"])
    elif args.action=="compare":
        print(json.dumps(blocks[args.block]["cells"][args.kind],indent=2))
    elif args.action=="history":
        row=histories[args.block][args.index]
        if row["env"]!=args.kind:
            raise SystemExit("Choose the matching environment for this history index (see docs/m5-review.md)")
        for x in row["points"]:
            x["support"]=Counter(k for _,k in x.pop("members"))
        print(json.dumps(row,indent=2))
    else:
        b=blocks[args.block]
        rows=b["traces"][args.kind]
        x=dict(rows[args.index])
        x.pop("result")
        policy={"stable":"lru","mixed":"threshold","drift":"adaptive"}[args.kind]
        d=x["dependency"]
        x["policy"]=policy
        x["representation"]="scalar" if d["n"]==1 else "lower Cholesky factor"
        x["reason"]={
            "hit":"dependency matched and residual passed",
            "invalidate":"revision mismatch or failed residual, rebuild",
            "bypass":"below dimension gate" if d["n"]==1 else "small, not recent, outside periodic sample",
            "miss":"no resident entry"
        }[x["event"]]
        if x["evicted"]:
            x["eviction_rule"]="minimum age-discounted dimension times capped support"
        if x["event"] in ("invalidate","miss") and not x["admitted"]:
            x["retention"]="insufficient space among entries ranked at or below candidate"
        builds=[z["ns"][3] for z in rows[:args.index] if z["dependency"]==d and z["event"]!="hit"]
        x["retrospective_prior_build_ns"]=median(builds) if builds else None
        x["observed_lifetime_saving_ns"]=median(b["cells"][args.kind]["never"]["times"])-median(b["cells"][args.kind][policy]["times"])
        x["phases"]=["route","lookup","transfer and check","build","solve and check","maintenance"]
        print(json.dumps(x,indent=2))
