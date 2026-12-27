"""Separate exploratory controls. No edits to primary data."""
from bisect import bisect_right
import json
import random
from statistics import mean,median
import subprocess
import sys
from time import perf_counter_ns as now

import a3
import b1
import m5
from m5_audit import load,require
from m5_design import request
from m5_history import replay,exposures
from m314_store import BASE,atomic,encode,digest,exclusive,save
from a3_tasks import clause


def panel(rng,pages):
    pages=pages.copy()
    rng.shuffle(pages)
    for page,items in pages:
        w,h=page["width"],page["height"]
        boxes=[(x,y,x+a,y+b) for x,y,a,b in (r["bbox"] for r in items)
               if 0<=x<x+a<=w and 0<=y<y+b<=h]
        rng.shuffle(boxes)
        probes=[[],[]]
        if len(boxes)<8:
            continue
        for k,(l,t,r,b) in enumerate(boxes):
            for _ in range(500):
                x,y=rng.randrange(w*100)/100,rng.randrange(h*100)/100
                if min(abs(x-l),abs(x-r),abs(y-t),abs(y-b))<.011:
                    continue
                yes=l<=x<=r and t<=y<=b
                if len(probes[yes])<4:
                    probes[yes].append((k,x,y,yes))
                    break
            if len(probes[0])==len(probes[1])==4:
                rows=probes[0]+probes[1]
                rng.shuffle(rows)
                return boxes,rows
    return None


def geometry(call):
    name="doclaynet"
    b1.prepare(name)
    by=b1.groups(name,"val")
    used=set(b1.choose(name,"regression",b1.registry(name),by,set())[0])
    ids=sorted(by.keys()-used-b1.groups(name,"test").keys())
    require(len(ids)==64)
    rng=random.Random(104100)
    a3.acquire(call,[])
    rows=[]
    for key in ids:
        result=panel(rng,by[key])
        if result is None:
            continue
        boxes,points=result
        tasks=[]
        for k,x,y,yes in points:
            l,t,r,b=boxes[k]
            cs=[clause("closed",[round(v*100) for v in axis],"px",[[2,0],[0,1]],str(j),"page","axis")
                for j,axis in enumerate(((x,r,l),(y,b,t)))]
            tasks.append(dict(observation="page",clauses=cs,budget=32))
        elapsed,answers=call("evaluate",["compiler",tasks])
        require(all(row["Ok"]["answer"]==str(pt[3]).lower() for row,pt in zip(answers,points,strict=True)))
        start=now()
        direct=[{i for i,(l,t,r,b) in enumerate(boxes) if l<=x<=r and t<=y<=b} for _,x,y,_ in points]
        split=now()
        index=sorted((l,i) for i,(l,_,_,_) in enumerate(boxes))
        built=now()
        found=[{i for _,i in index[:bisect_right(index,(x,len(boxes)))]
                if boxes[i][1]<=y<=boxes[i][3] and x<=boxes[i][2]} for _,x,y,_ in points]
        end=now()
        require(direct==found)
        rows.append([digest(encode(key)),len(boxes),split-start,built-split,end-built,elapsed])
    require(rows)
    return rows


def crossover(call):
    output=[]
    for seed in range(104101,104113):
        rng=random.Random(seed)
        for length in (1,2,4,8,16,32):
            q=request(seed,"stable","never",loops=100)
            rows=q["jobs"]
            q["jobs"]=[rows[0][:3]+[r[3]] for r in rows[:length]]
            stats={"never":[],"lru":[]}
            for _ in range(3):
                checks=[]
                for p in rng.sample(list(stats),2):
                    r=call("run",dict(q,policy=p))
                    stats[p].append(r["ns"]/100)
                    checks.append(r["sum"])
                require(checks[0]==checks[1])
            output.append([length,*map(median,stats.values())])
    return output


def run(path):
    blocks,_,histories=load(path)
    with exclusive(BASE/"benchmark.lock"),subprocess.Popen([a3.BIN],stdin=-1,stdout=-1) as w:
        geo=geometry(a3.rpc(w))
    with exclusive(BASE/"benchmark.lock"),subprocess.Popen([m5.BIN],stdin=-1,stdout=-1) as w:
        prefix=crossover(a3.rpc(w))
    for j,h in enumerate(histories):
        seed=103000+j
        events=exposures(seed,"shift",10000)
        for g in range(8):
            key=a3.GROUPS[g]
            expected=next(x["points"] for x in h if (x["env"],x["mode"],x["group"])==("shift","natural",key))
            for x,y in zip(expected,replay(seed,g,"natural",events),strict=True):
                require(x["choices"]==y["choices"] and x["route"]==y["route"])
    def fixed(b,k):
        a=b["cells"][k]
        return 1-median(a["adaptive"]["times"])/median(a["lru"]["times"])
    result=dict(documents=len(geo),excluded=64-len(geo),per_class=len(geo)*4,
        median_ns=[median(x[j] for x in geo) for j in range(2,6)],
        prefix_ns={n:[median(x[j] for x in prefix if x[0]==n) for j in [1,2]]
                   for n in sorted({x[0] for x in prefix})},
        fixed_lru={k:mean(fixed(b,k) for b in blocks) for k in ("drift","small")},
        identical=48)
    result["digest"]=save(path/"supplement.local","supplement1",[geo,prefix])
    atomic(path/"supplement.json",encode(result))
    print(result)


if __name__=="__main__":
    run(BASE/"m5"/str(int(sys.argv[1])))
