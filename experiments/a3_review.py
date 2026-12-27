"""Outcome evaluation only. No target answers passed into search."""
from collections import Counter
import json
from statistics import mean,median
import numpy as np

from m314_store import atomic,read,encode,digest
from a3_tasks import targets,history,GROUPS,METHODS,ROUTES


def interval(x):
    a=np.array(x,dtype=float)
    draws=a[np.random.default_rng(98399).integers(0,len(a),(4000,len(a)))].mean(axis=1)
    return [float(a.mean()),*map(float,np.quantile(draws,[.00625,.99375]))]


def relevant(c):
    if c["goal"]=="closed":
        v=[x*(10 if u=="cm" else 1) for x,u in zip(c["ports"],c["units"],strict=True)]
        return set(ROUTES)-({"chain"} if max(v)-min(v)>15 else set())
    return {dict(route="path",precedes="clock",member="set")[c["goal"]]}


def ranking(b,m):
    src={x["id"]:x for x in history(b["seed"],4)}
    metrics=[]
    for item,row in zip(targets(b["seed"]),b["methods"][m]["results"],strict=True):
        if item["kind"] not in ("shared","wide","network","time","rule"):
            continue
        valid=relevant(item["problem"]["clauses"][0])
        r=row["Ok"]
        candidates=r["candidates"][0]
        good=[a["recipe"] in valid and src[a["id"]]["example"]["revision"]==1 for a in candidates]
        hits=sum(good[:3])
        metrics.append([bool(hits),hits/3,hits/len(valid),1/(1+good.index(True)) if any(good) else 0,
                        len(good),sum(not x for x in good),r["reused"]])
    if len(metrics)!=25:
        raise ValueError("panel")
    return np.array(metrics).mean(axis=0)


def distance(a,b):
    return mean(x!=y for x,y in zip(a["routes"][2:14],b["routes"][2:14],strict=True))


def summarize(d):
    blocks=d["blocks"]
    if len(blocks)!=32:raise ValueError("incomplete")
    ranks={m:np.array([ranking(b,m) for b in blocks]) for m in METHODS}
    times={m:[median(x[m] for x in b["timings"]) for b in blocks] for m in blocks[0]["timings"][0]}
    h1=ranks["structural"][:,0]-ranks["identity"][:,0]
    h2=1-np.array(times["hybrid"])/times["compiler"]
    h3=[]
    h4=[]
    modes=Counter()
    for b in blocks:
        p=[b["populations"][g]["cold"] for g in GROUPS]
        c=b["controls"]
        h3.append(distance(p[0],p[1])-distance(p[6],p[7]))
        h4.append(mean(distance(p[i],p[1-i])-distance(c["swap"+str(i)],p[1-i]) for i in (0,1)))
        for k in ["reverse","clone","restore","swap","clear","subset","irrelevant"]:
            for i in (0,1):
                ref={"clear":5,"swap":1-i,"irrelevant":5}.get(k,i)
                modes[k]+=distance(c[k+str(i)],p[ref])/64
        for k in ("small","bytes","expense"):
            modes[k]+=distance(c[k+"0"],c[k+"1"])/32
        modes["random"]+=distance(p[6],p[7])/32
        modes["specialists"]+=distance(p[0],p[1])/32
        modes["redundant"]+=distance(c["redundant"],c["diverse"])/32
        modes["noise"]+=distance(c["noise"],c["diverse"])/32
    groups={}
    for g in GROUPS:
        rows=[b["populations"][g] for b in blocks]
        hist=Counter(r["cold"]["routes"][2][0] for r in rows)
        traces=[x["Ok"] for r in rows for x in r["cold"]["results"] if "Ok" in x]
        groups[g]=dict(first_routes=dict(hist),acquire_ns=median(r["ns"] for r in rows),
            snapshot_bytes=median(r["snapshot"][0] for r in rows),
            restore_ns=median(r["restore"] for r in rows),warm_panel_ns=median(r["warm"]["ns"] for r in rows),
            restored_panel_ns=median(r["cold"]["ns"] for r in rows),
            steps=mean(t["steps"] for t in traces),
            phase_ns=np.array([t["times"] for t in traces]).mean(axis=0).tolist(),
            lifetime_ns=median(r["ns"]+r["snapshot"][1]+r["restore"]+r["cold"]["ns"] for r in rows))
    physical={}
    for m,r in d["meters"]["arms"].items():
        physical[m]=dict(ns=r["ns"]/r["n"],cpu_ns=r["cpu_s"]*1e9/r["n"],
              package_uj=(r["hi"]-r["lo"])*.0036/r["n"] if r["hi"]>r["lo"] and r["ns"]>=1e8 else None)
    return dict(primary={k:interval(v) for k,v in zip(["H1","H2","H3","H4"],[h1,h2,h3,h4])},
              ranking={k:v.mean(axis=0).tolist() for k,v in ranks.items()},
              control_distances=dict(modes),histories=groups,physical=physical,
              timings={k:[median(v),float(np.quantile(v,.95)),max(v)] for k,v in times.items()},
              scale=d["meters"]["scale"],external=d["external"])


def report(path,args):
    blob=(path/"raw.json").read_bytes()
    d=json.loads(blob)
    key=digest(encode(d["meta"]))
    for name,data in [(str(i),b) for i,b in enumerate(d["blocks"])]+[(k,d[k]) for k in ("meters","external")]:
        if read(path/(name+".bin"),key+name)!=data:
            raise ValueError("checkpoint mismatch")
    if args.action=="review":
        s=summarize(d)
        s["sha256"]=digest(blob)
        atomic(path/"summary.json",json.dumps(s,indent=2,allow_nan=False).encode()+b"\n")
        print(json.dumps(s["primary"]))
        return
    if not 0<=args.block<32 or not 0<=args.index<45:
        raise ValueError("block 0..31, index 0..44")
    b=d["blocks"][args.block]
    def trace(g):
        item=b["populations"][g]
        r=item["cold"]["results"][args.index]
        problem=targets(b["seed"])[args.index]["problem"]
        if "Err" in r:return dict(r,problem=problem,validated=False)
        t=r["Ok"]
        t["problem"]=problem
        t["validated"]=True
        sources={x["id"]:x for x in history(b["seed"],GROUPS.index(g))}
        t["representatives"]={v["id"]:sources[v["id"]] for row in t["candidates"] for v in row}
        t["reason"]="distinct accepted evidence votes, canonical tie order; fallback compiler on miss"
        t["acquisition_ns"]=item["ns"]
        t["timing_fields"]=["search","mapping","composition","planning","execution"]
        t["observed_panel_delta_vs_compiler_ns"]=item["cold"]["ns"]-b["methods"]["compiler"]["ns"]
        return t
    if args.action=="compare":
        print(json.dumps({g:{k:v for k,v in trace(g).items() if k in ("choices","answer","reused","Err",
                   "steps","observed_panel_delta_vs_compiler_ns")} for g in GROUPS}))
    else:
        t=trace(args.history)
        fields={"search":"candidates","related":"candidates","discover":"candidates","map":"maps",
                "execute":"answer"}
        print(json.dumps(t.get(fields.get(args.action),t),indent=2))
