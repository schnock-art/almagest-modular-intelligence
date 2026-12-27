"""Registered L2.1 summaries. No fitting or access by the translators."""
import json
from collections import Counter
import re
import numpy as np
from l21 import TAGS,SEEDS,TIMED,BEST
from l21_eval import complexity,ceiling,alternatives
from m314_store import read,encode,digest,atomic
from e42_review import resources


def bounds(v):
    return np.quantile(v,[1/160,159/160]).tolist()


def inference(a,groups,masks):
    rng=np.random.default_rng(2141)
    seeds=rng.integers(3,size=(20000,3))
    def resample(name):
        mask=masks[name]
        families,ix=np.unique(groups[mask],return_inverse=True)
        totals=np.eye(len(families))[ix].T
        freq=rng.multinomial(len(families),np.ones(len(families))/len(families),size=20000)
        return freq@(totals@a[mask]),(freq@totals.sum(1))[:,None]
    def col(v,k):
        if k in TAGS:
            return v[:,TAGS.index(k)]
        sub=v[:,[TAGS.index(k+str(i)) for i in SEEDS]]
        return np.take_along_axis(sub,seeds,axis=1).mean(1)
    def rates(name):
        x,y=resample(name)
        return x/y
    single=rates("held")
    h1=col(single,"frozen")
    h2=col(single,"diverse2048-")-np.maximum(col(single,"rules"),col(single,"legacy"))
    mix=rates("novel")
    s,d,l,b=[col(mix,k+"-") for k in ["repeat512","diverse512","repeat2048","diverse2048"]]
    x,y=resample("within")
    u,v=resample("generated")
    inside=(x+u)/(y+v)
    h4=col(inside,"diverse2048-")
    deep=rates("nested")
    broad=rates("external")
    return dict(H1=bounds(h1),H2=bounds(h2),H3=bounds(d-l),H4=bounds(h4),
                diversity=bounds((d-s+b-l)/2),capacity=bounds((l-s+b-d)/2),
                nested=bounds(col(deep,"diverse2048-")),external=bounds(col(broad,"diverse2048-")),
                familiar=bounds(col(rates("known"),"legacy")),
                hybrid=bounds(col(inside,"fallback")-np.maximum(col(inside,"rules"),col(inside,BEST))))


def review(path,key,index=None):
    ext,stress,amb=read(path/"panel",key)
    cases=ext+stress
    if index is not None:
        c=cases[index]
        print(c["q"],"reference",c["gold"])
        for tag in ("legacy","rules","frozen17",BEST,"fallback","agreement"):
            row=read(path/("rows-"+tag),key)[0][index]
            print(tag,"semantic, answer, issued, prediction ns, total ns, reason, confidence, probes, falsified",row)
        return
    groups=np.array([r["family"] for r in cases])
    d=np.array([r.get("depth",0) for r in cases])
    supported=np.array([ceiling(c["p"]) for c in cases])
    masks=dict(external=d==0,within=(d==0)&supported,generated=d>0,inside=supported,
               known=(d==1)&(groups<4),held=(d==1)&(groups>=4),novel=(d>0)&(groups>=4),
               nested=(d==3)&(groups>=4),single=d==1,double=d==2,triple=d==3)
    def totals(rows,mask):
        return np.array([r[:3] for r in rows])[mask].sum(0).tolist()
    table={}
    matrix=[]
    measures={}
    stats=np.array([complexity(c) for c in cases])
    for tag in TAGS:
        rows,ood=read(path/("rows-"+tag),key)
        if len(rows)!=len(cases):
            raise ValueError("length")
        matrix.append([r[0] for r in rows])
        table[tag]={k:totals(rows,m) for k,m in masks.items()}
        table[tag].update(ood_proposals=ood,failures=Counter(r[5] for r in rows),
            challenged=[sum(r[8] for r in rows),sum(r[7]>0 for r in rows),sum(r[1] for r in rows)],
            held_depth_hits=[sum(r[0] for i,r in enumerate(rows) if d[i]==j and groups[i]>=4) for j in (1,2,3)])
        worker,meta,cold=read(path/("meta-"+tag),key)
        table[tag]["load_s"]=worker["load_ns"]/1e9
        if tag in TIMED:
            work,window,_=read(path/("meta-time-"+tag),key)
            sample=np.array(work["sample"])
            measures[tag]=dict(pred_us=np.percentile(sample[:,3],[50,95,99]).tolist(),
                total_us=np.percentile(sample[:,4],[50,95,99]).tolist(),
                hits=sample[:,:3].sum(0).tolist(),worker_cpu=work["cpu"],peak=work["peak"],**resources([window]))
            for k in ("pred_us","total_us"):
                measures[tag][k]=[v/1000 for v in measures[tag][k]]
        if tag==BEST:
            table[tag]["complexity"]={}
            for i,k in enumerate("words objects relations filters depth branch unique ops bytes".split()):
                bins=stats[:len(ext),i]
                table[tag]["complexity"][k]={int(n):[int(sum(np.array(matrix[-1][:len(ext)])[bins==n])),int(sum(bins==n))] for n in np.unique(bins)}
    a=np.array(matrix).T
    ci=inference(a,groups,masks)
    train,win,start=read(path/"meta-train",key)
    templates=set()
    for c in ext:
        templates.add(re.sub(r"\b(red|blue|green|yellow|brown|cyan|purple|gray|sphere|cube|cylinder|small|large|metal|rubber)s?\b","#",c["q"].lower()))
    results=dict(identity=key,panel=read(path/"panel",key,verify_only=True),panel_sha=digest(encode([ext,stress,amb])),
        sizes={k:int(m.sum()) for k,m in masks.items()},families=len(set(groups[:len(ext)])),surface_patterns=len(templates),
        programs=len({encode([(op,refs) for op,refs,p in c["p"]]) for c in ext}),
        table=table,timing=measures,ambiguity=alternatives(amb),intervals=ci,
        training=dict(worker=train,cold_s=start,**resources([win])),models={k:read(path/k,key) for k in TAGS if (path/k).exists()})
    atomic(path/"review.json",encode(results))
    print(results["sizes"],ci)
    for tag in TAGS:
        print(tag,*[table[tag][k][0] for k in ("external","inside","known","held","novel","nested")])
