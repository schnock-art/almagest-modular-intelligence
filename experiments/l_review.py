"""Paired L2 scoring, separate from the fitting worker."""
from collections import Counter
import random
import json
import numpy as np
from l_controller import cases,typed,text,resources,SEEDS
from l_eval import lexical,evaluate
from language import parse,solve
from e42_bridge import score
from l_graph import graph
from m314_store import read,encode,atomic,digest


def predict(fn,q):
    try:
        return fn(q)
    except ValueError:
        return None


def intervals(metrics,simple,qwen):
    rng=np.random.default_rng(324)
    heads=[str(x) for x in SEEDS]
    diffs=[]
    paired=[]
    names=heads+["rules","lex"]
    x=np.array([metrics[k]["stress"] for k in names])[:,:,0].reshape(5,24,3,8).mean(2)
    families=np.array([c["family"] for c in simple])
    y=np.array([metrics[k]["simple"] for k in heads])
    for _ in range(200):
        forms=rng.integers(8,size=(100,8))
        attrs=rng.integers(24,size=(100,24))
        seeds=rng.integers(3,size=(100,3))
        a=x[:,attrs[:,:,None],forms[:,None,:]].mean((2,3)).T
        diffs.extend(np.take_along_axis(a,seeds,axis=1).mean(1)-a[:,3:].max(1))
        keys=np.unique(families)
        counts=(rng.choice(keys,(100,len(keys)))[:,:,None]==families).sum(1)
        mean=y[seeds].mean(1)
        v=mean[:,:,1]
        z=np.stack([v-qwen["typed"],v-qwen["direct"],mean[:,:,2],v],axis=2)
        paired.extend((counts[:,:,None]*z).sum(1)/counts.sum(1)[:,None])
    def bounds(x):
        return np.quantile(x,[1/120,119/120],axis=0).tolist()
    return dict(H2=bounds(diffs),external=bounds(paired),families=len(keys))


def review(path,key,index,trace):
    stress,simple,broad,bad=cases(path)
    allcases=stress+simple+broad
    pred=json.loads((path/"pred").read_bytes())
    if trace:
        c=simple[index]
        print(c["q"])
        for tag in ("17","17-flat","teacher"):
            if tag in pred:
                g,p=pred[tag]["pred"][len(stress)+index]
                try:
                    result=solve(g,c["scene"])
                except ValueError as e:
                    result=str(e)
                print(tag,p,g,result)
        return
    questions=[c["q"] for c in allcases]+bad
    if encode(questions)!=(path/"questions").read_bytes():
        raise ValueError("input drift")
    for tag,fn in [("lex",lexical),("rules",parse)]:
        pred[tag]=dict(pred=[[predict(fn,q),1] for q in questions])
    metrics={}
    summary={}
    for tag,entry in pred.items():
        guesses=entry["pred"]
        if len(guesses)!=len(questions):
            raise ValueError("prediction count")
        summary[tag]={k:v for k,v in entry.items() if k!="pred"}
        metrics[tag]={}
        pos=0
        for name,pop in (("stress",stress),("simple",simple),("broad",broad)):
            subset=guesses[pos:pos+len(pop)]
            pos+=len(pop)
            a=np.array([evaluate(c,g) for c,(g,p) in zip(pop,subset)])
            metrics[tag][name]=a
            mask=np.array([p>=.8 for g,p in subset])
            summary[tag][name]=dict(total=a.sum(0).tolist(),selected=a[mask].sum(0).tolist(),
                  above=int(mask.sum()),confidence=float(np.mean([p for g,p in subset])))
            if name=="stress":
                summary[tag]["forms"]=a[:,0].reshape(-1,8).sum(0).tolist()
                summary[tag]["all_three"]=int(a[:,0].reshape(24,3,8).all(1).sum())
        summary[tag]["ood"]=[sum(g is not None and p>=b for g,p in guesses[pos:]) for b in (0,.8)]
    warm,records=read(path/"test",key)
    jobs=[(i,a) for i in range(len(simple)) for a in ("direct","typed")]
    random.Random(314).shuffle(jobs)
    qwen={k:[0]*len(simple) for k in ("direct","typed")}
    report={}
    for arm in qwen:
        rr=[]
        covered=exact=0
        for (i,a),r in zip(jobs,records,strict=True):
            if a!=arm:
                continue
            if r["arm"]!=a:
                raise ValueError("arm order")
            c=simple[i]
            y=score(text(r),arm,c["scene"])[0]
            covered+=y not in ("refuse",None)
            exact+=arm=="typed" and typed(r)==c["goal"]
            qwen[arm][i]=int(y==c["gold"])
            rr.append(r)
        report[arm]=dict(correct=sum(qwen[arm]),issued=covered,exact=exact,**resources(rr))
    report["warm"]=resources([warm])
    tw,tr=read(path/"teacher_samples",key)
    report["teacher"]=resources(tr)
    report["teacher_warm"]=resources([tw])
    report["training"]=resources([read(path/"training",key)])
    for r,m in read(path/"bench",key):
        report[r["arm"]]=dict(**r,**resources([m]))
    expected={"count":"integer","exist":"truth","greater_than":"truth","less_than":"truth"}
    checked=0
    for c in broad+simple:
        op=c["program"][-1][0]
        kind=expected.get(op,"truth" if op.startswith("equal_") else op.removeprefix("query_"))
        checked+=graph(c["program"],c["scene"],kind)==c["gold"]
    out=dict(key=key,graph=checked,intervals=intervals(metrics,simple,qwen),summary=summary,cost=report,
             fit={k:json.loads((path/(k+".json")).read_bytes()) for k in pred if (path/(k+".json")).exists()},
             panel=digest(encode(questions)))
    atomic(path/"review.json",encode(out))
    print(checked,out["intervals"])
    for k,v in summary.items():
        print(k,v["stress"]["total"],v["simple"]["total"],v["broad"]["total"],v["ood"])
    for k,v in report.items():
        print(k,v.get("correct",v.get("ok")),v.get("issued"),round(v["window_s"],4),v["pkg_J"],v["gpu_J"])
