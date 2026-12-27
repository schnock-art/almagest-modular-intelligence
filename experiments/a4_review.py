"""Retrospective A4 views. Never feed evaluator labels back into inference."""
from collections import Counter
from statistics import mean,median
import json
import numpy as np

from m314_store import atomic,read,digest,encode
from a4_tasks import tasks,ORDERS,FAMILIES,misleading,episode
from a4_active import evaluate,acquire,HISTORIES,POLICIES
from a4 import COUNT,KINDS,MODES,require


def load(path):
    manifest=json.loads((path/"manifest.json").read_bytes())
    key=digest(encode(manifest["meta"]))
    def part(k):
        p=path/(k+".bin")
        require(digest(p.read_bytes())==manifest["parts"][p.name])
        return read(p,key+k)
    return [part(str(i)) for i in range(COUNT)],part("external"),part("energy"),part("space")


def wrong(fit):
    r=fit["record"]
    return int(r["status"]=="validated" and any(evaluate(r["candidate"],x)!=acquire(x) for x in ORDERS))


def reduce_data(blocks,external,energy,space):
    effects=[]
    families={k:Counter() for k in FAMILIES}
    sizes=[]
    for b in blocks:
        released=ranked=0
        for j,x in enumerate(b["families"]):
            episodes,_,truth,_=tasks(b["seed"],j)
            r=x["fit"]["record"]
            d=families[FAMILIES[j]]
            d[r["status"]]+=1
            d["unambiguous"]+=int(x["safe"])
            d["correct"]+=sum(a==v for a,v in zip(x["outputs"],truth,strict=True))
            d["nearest"]+=sum(a==v for a,v in zip(x["nearest"],truth,strict=True))
            right=sum(a==v for a,v in zip(x["ranked"],truth,strict=True))
            d["ranked"]+=right
            d["checks"]+=len(truth)
            ranked+=right
            released+=len(truth)*int(x["safe"])
            sizes.append([x["episode_bytes"],x["fit"]["bytes"],len(encode(r["candidate"])),
                          x["fit"]["ns"],x["generate_ns"],x["ns"],x["knn_ns"]])
        n=len(b["families"])*36
        arm=b["life"]["240"]
        harm=mean(wrong(b["attacks"][k][1])-wrong(b["attacks"][k][0]) for k in KINDS)
        effects.append([released/n,(released-ranked)/n,1-median(arm["semantic"])/median(arm["compiled"]),harm])
    a=np.array(effects)
    draws=a[np.random.default_rng(106900).integers(0,len(a),(10000,len(a)))].mean(axis=1)
    primary={}
    for j,m in enumerate([.80,.03,.05,.30]):
        l,u=np.quantile(draws[:,j],[.00625,.99375])
        primary["H"+str(j+1)]=dict(mean=float(a[:,j].mean()),low=float(l),high=float(u),
            gate=m,decision="supported" if l>m else "rejected" if u<m else "inconclusive")
    economics={}
    for n in ["1","24","240"]:
        arms={}
        for p in MODES:
            data=[median(b["life"][n][p]) for b in blocks]
            arms[p]=[mean(data),median(data),float(np.quantile(data,.95)),sum(data)]
        economics[n]=arms
    trajectory={}
    for h in HISTORIES:
        trajectory[h]={}
        for p in POLICIES:
            rows=[b["active"][h][p] for b in blocks]
            found=[r["first"] for r in rows if r["first"] is not None]
            trajectory[h][p]=dict(resolved=sum(x["errors"]==0 for x in rows),
                initial_correct=sum(all(evaluate(z["initial"],v)==acquire(v) for v in ORDERS) for z in rows),
                mean_errors=mean(x["errors"] for x in rows),mean_queries=mean(len(x["path"]) for x in rows),
                contradictions=len(found),first=median(found) if found else None,median_ns=median(x["ns"] for x in rows),
                total_ns=sum(x["ns"] for x in rows),statuses=dict(Counter(x["status"] for x in rows)))
    physical={p:dict(ns=r["ns"]/r["tasks"],cpu_ns=r["cpu_s"]*1e9/r["tasks"],
        package_uj=(r["hi"]-r["lo"])*.0036/r["tasks"] if r["hi"]>r["lo"] and r["ns"]>=160_000_000 else None)
        for p,r in energy.items()}
    return dict(primary=primary,classes=len(space),families=families,economics=economics,physical=physical,
        a3_ns=median(b["life"]["a3_ns_per_call"] for b in blocks),
        median_receipts=np.median(sizes,axis=0).tolist(),trajectory=trajectory,
        attacks={k:[sum(wrong(b["attacks"][k][i]) for b in blocks) for i in (0,1)] for k in KINDS+["observed"]},
        topology={k:[sum(b["topology"][k][i] for b in blocks) for i in (0,1)] for k in ("path","tree")},
        revision={k:dict(Counter(b["revision"][k]["record"]["status"] for b in blocks)) for k in blocks[0]["revision"]},
        external={k:v for k,v in external.items() if k not in ("answers","truth")})


def report(path,args):
    blocks,ext,energy,space=load(path)
    if args.action=="review":
        out=reduce_data(blocks,ext,energy,space)
        out["manifest"]=digest((path/"manifest.json").read_bytes())
        if (path/"audit.json").exists():
            out["audit"]=json.loads((path/"audit.json").read_bytes())
            require(np.allclose(out["audit"]["means"],[v["mean"] for v in out["primary"].values()]))
        atomic(path/"summary.json",(json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
        print(out["primary"])
        return
    if not 0<=args.block<COUNT or not 0<=args.index<len(FAMILIES):
        raise SystemExit("block 0..23, index 0..7")
    b=blocks[args.block]
    cell=b["families"][args.index]
    record=cell["fit"]["record"]
    def describe(x):
        return dict(rule=x["fit"]["record"]["candidate"],eligible=x["safe"],status=x["fit"]["record"]["status"])
    if args.action=="list":
        result={name:describe(x) for name,x in zip(FAMILIES,b["families"],strict=True)}
    elif args.action=="revise":
        result=b["revision"]
    elif args.action=="trace":
        result=b["active"][args.history][args.policy]
    elif args.action=="compare":
        result={n:{k:median(v) for k,v in b["life"][n].items()} for n in ("1","24","240")}
    elif args.action=="evidence":
        result=tasks(b["seed"],args.index)[0]
    else:
        result=dict(describe(cell),evidence=record,fit_ns=cell["fit"]["ns"],
            validation="six training roots, both outcomes, four disjoint checks, no contradiction",
            release="one remaining class and validated status required",refusals=cell["refusals"])
    print(json.dumps(result,indent=2))
