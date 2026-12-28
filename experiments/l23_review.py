"""Offline outcome reduction. Reference labels remain evaluator-only."""
from collections import Counter,defaultdict
from copy import deepcopy
import json
from time import perf_counter_ns as now
import numpy as np
from m314_store import read,encode,digest,atomic
from l22_graph import signature,run,plan
from l21_eval import ceiling,sort,worlds
from e42_review import resources


def counts(n):
    return np.random.default_rng(22303).multinomial(n,np.ones(n)/n,size=20000)


def ci(v):
    return np.quantile(v,[.00625,.99375],axis=0).tolist()


def latency(v):
    return (np.percentile(v,[50,95,99])/1000).tolist()


def probes(c):
    yield from worlds(dict(c,scene=c["s"]))
    for insert in (True,False):
        s=deepcopy(c["s"])
        if insert:
            s["objects"].append(dict(s["objects"][0]))
            for links in s["relationships"].values():
                for row in links:
                    if 0 in row:row.append(len(links))
                links.append(links[0].copy())
        else:
            s["objects"].pop()
            for links in s["relationships"].values():
                links.pop()
                for row in links:
                    if len(links) in row:row.remove(len(links))
        try:
            y=run(c["p"],s)
        except ValueError:
            continue
        yield s,y


def evaluate(c,p):
    if not p:return None,"translation"
    try:return run(p,c["s"]),"issued"
    except ValueError as e:return None,str(e)


def linguistic(path,key,index):
    cases=read(path/"cases",key)
    pred=read(path/"pred",key)
    if index is not None:
        c=cases[index]
        print(c["q"],"reference",c["gold"])
        for tag in ("linear","expanded","expanded-diverse2048-17","fallback"):
            p,conf,ns=pred[tag][index]
            print(tag,conf,ns,evaluate(c,p),p)
        return
    fam=np.array([c["family"] for c in cases])
    ids,ix=np.unique(fam,return_inverse=True)
    weights=counts(len(ids))
    totals=np.eye(len(ids))[ix].T
    def interval(x):
        return ci(weights@(totals@x)/(weights@totals.sum(1)))
    linear=np.array([int(ceiling(c["p"])) for c in cases])
    supplied=[]
    volumes=[]
    for c in cases:
        p=c["p"]
        dag=plan(p,sort(p))
        volumes.append([len(p),len(dag["nodes"]),len(encode(p)),len(encode(dag))])
        supplied.append(int(run(p,c["s"],sort(p))==c["gold"]))
    out=dict(n=len(cases),families=len(ids),linear=int(linear.sum()),supplied=sum(supplied),
             H1=interval(np.array(supplied)-linear),mean_sizes=np.mean(volumes,0).tolist(),
             manifest=digest(encode(cases)),arms={})
    results={}
    for name,rows in pred.items():
        stats=Counter()
        detail=[]
        check_times=[]
        exec_times=[]
        failures=Counter()
        for j,(c,(p,conf,t)) in enumerate(zip(cases,rows,strict=True)):
            t0=now()
            y,status=evaluate(c,p)
            exec_times.append(now()-t0)
            correct=y==c["gold"]
            faithful=correct and signature(p)==signature(c["p"])
            issued=y is not None
            detail.append([int(faithful),int(issued and not correct)])
            stats.update(issued=int(issued),correct=int(correct),faithful=int(faithful),
                         exact=int(correct and p==c["p"]),inside=int(faithful and linear[j]),
                         wrong=int(issued and not correct),unfaithful=int(issued and not faithful))
            if not faithful:failures[status]+=1
            if correct and not faithful:
                t0=now()
                tested=failed=0
                for s,expected in probes(c):
                    tested+=1
                    if evaluate(dict(c,s=s),p)[0]!=expected:
                        failed=1
                        break
                stats.update(tested=int(tested>0),falsified=failed)
                if failed and "example" not in stats:stats["example"]=j
                check_times.append(now()-t0)
        results[name]=np.array(detail)
        out["arms"][name]=dict(stats,failures=failures,parse_us=latency([r[2] for r in rows]),
                               execute_us=latency(exec_times),probe_ms=sum(check_times)/1e6)
    out["H2"]=[interval(x) for x in (results["expanded"]-results["linear"]).T]
    return out


def decision(r,y):
    issued=r["status"] in ("answered","unknown")
    ok=issued and type(r["answer"])==type(y) and r["answer"]==y
    return np.array([int(ok),int(issued),int(issued and not ok),int(r["status"]=="unknown")])


def visual(path,key,index):
    cases=[c for v in range(2) for j in range(8) for c in read(path/f"{v}-{j}",key)]
    if index is not None:
        print(json.dumps(cases[index],indent=2))
        return
    groups=defaultdict(list)
    for c in cases:
        for tag in c["rows"][0]["arms"]:
            groups[tag].append(sum(decision(r["arms"][tag],r["gold"]) for r in c["rows"]))
    out=dict(manifest=digest(encode(cases)),cold_ms=read(path/"cold",key)/1e6,
             interpretation=sum(r["goal"]==r["parsed"] for c in cases for r in c["rows"]),arms={})
    for tag,v in groups.items():
        out["arms"][tag]=[np.sum(x,axis=0).tolist() for x in (v[:96],v[96:],v)]
    rng=np.random.default_rng(22303)
    w=np.hstack([rng.multinomial(96,[1/96]*96,size=20000) for _ in range(2)])
    diagnostic=w@np.array(groups["diagnostic"])[:,2]
    protected=w@np.array(groups["protected"])[:,2]
    out["H3"]=dict(reduction=ci(1-protected/np.maximum(1,diagnostic)) if diagnostic.min()>0 else None,
                   coverage=ci(w@np.array(groups["F"])[:,1]/1152),
                   accuracy_loss=ci(w@(np.array(groups["B"])-np.array(groups["F"]))[:,0]/1152))
    amb=read(path/"ambiguity",key)
    out["H4"]={k:sum(a[k] for a in amb) for k in amb[0]}
    out["H4"]["interval"]=ci(1-counts(len(amb))@np.array([r["ask"] for r in amb],dtype=int)/len(amb))
    out["windows"]={}
    baseline=None
    for route in ("full","select","cache"):
        meta,rows=read(path/route,key)
        values=[r["result"] for r in rows]
        if baseline is None:baseline=values
        out["windows"][route]=dict(**resources([meta]),ops=sum(r["ops"] for r in rows),
             share=float(np.median([r["perception"]/r["total"] for r in rows])),
             differences=sum(x!=y for x,y in zip(baseline,values)),
             stages_us={k:latency([r[k] for r in rows]) for k in ("plan","perception","verify","format","total")})
    return out


def review(stage,path,key,index):
    result=(linguistic if stage=="l22" else visual)(path,key,index)
    if result:
        atomic(path/"review.json",encode(result))
        if stage=="l22":
            for k,r in result["arms"].items():print(k,r["faithful"],r["correct"],r["wrong"],r.get("falsified"))
        print({k:v for k,v in result.items() if k not in ("arms","windows")})
