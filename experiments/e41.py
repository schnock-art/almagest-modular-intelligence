"""Checkpointed E4.1 driver. Only the run command accesses confirmatory inputs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import random
import subprocess
from statistics import median
from time import perf_counter_ns as clock

from e4 import (BASE, ROOT, AMI, WORKER, Engine, Jobs, Package, psutil, observe,
                atomic, save, read, encode, digest, exclusive, signature)
from e41_queue import RECIPES, collect, execute
from e41_scene import POLICIES, collect_scene, scene, play


def pilot(j):
    t=clock()
    qs=[collect(j,-1,i,70200) for i in range(8)]
    q=(clock()-t)/8e6
    t=clock()
    ss=[collect_scene(j,scene(g,0,70100)) for g in range(8)]
    print("ms/queue",round(q,2),"ms/scene",round((clock()-t)/8e6,2),
          "calls",sum(bool(x["call"]) for x in qs),"first",[s["first"][0] for s in ss])


def physical(j,procs,meter,q,scenes,price):
    out={}
    def window(key,fn):
        def batch():
            start=clock()
            for i in range(1,3001):
                fn()
                if clock()-start>=100_000_000:
                    return i
            raise ValueError("window")
        r,n=observe(batch,procs,meter)
        out[key]=dict(r,n=n)
    rng=random.Random(8875)
    order=[(f,a) for f in range(len(q)) for a in (0,1)]
    rng.shuffle(order)
    for f,a in order:
        s=q[f][12]["spec"]
        window(f"{f}-{a}",lambda:execute(j,s,bool(a)))
    subset=[group[3] for group in scenes]
    for p in rng.sample(POLICIES,len(POLICIES)):
        def live():
            return [play(r,p,price,j) for r in subset]
        row,values=observe(live,procs,meter)
        if values!=[play(r,p,price) for r in subset]:
            raise ValueError("live divergence")
        out[p]=dict(row,n=len(values),correct=sum(v[0]==r["s"]["truth"]
                    for r,v in zip(subset,values,strict=True)))
    return out


def overlap(j):
    with subprocess.Popen([WORKER],stdin=-1,stdout=-1) as worker, ThreadPoolExecutor(2) as pool:
        other=Jobs(j.engine,worker,j.path)
        def run(w):
            t=clock()
            w.rpc("probe",[98,1024,"fresh",20000])
            return clock()-t
        out=[]
        for _ in range(5):
            t=clock()
            children=list(pool.map(run,[j,other]))
            out.append([clock()-t,*children])
        worker.stdin.close()
        return out


def campaign(path,j,worker,start):
    import a11
    _,alloc=a11.preflight()
    sources=sorted(list(ROOT.glob("experiments/e41*.py"))+[ROOT/"experiments"/(x+".py")
        for x in ("e4","e4_blind","e4_jobs","e4_looks","e1_energy","a2_audit","a2_freeze")])
    meta=dict(src=signature([str(x.relative_to(ROOT)) for x in sources]),
              binaries={x.name:digest(x.read_bytes()) for x in (AMI,WORKER,a11.ALLOC)})
    key=digest(encode(meta))
    def part(name,fn):
        p=path/(name+".bin")
        if clock()-start>900e9:
            raise TimeoutError("budget")
        if not p.exists():
            save(p,key+name,fn())
        return read(p,key+name)
    price=part("price",lambda:median(collect_scene(j,scene(0,i,71400))["cost"][0] for i in range(9)))
    q=[[] for _ in RECIPES]
    scenes=[[] for _ in range(40)]
    rng=random.Random(842)
    for f in rng.sample(range(len(q)),len(q)):
        order=rng.sample(range(20),20)
        q[f]=part("q"+str(f),lambda:[r for _,r in sorted((i,collect(j,f,i)) for i in order)])
    for g in rng.sample(range(40),40):
        scenes[g]=part("s"+str(g),lambda:[collect_scene(j,scene(g,i)) for i in range(26)])
    meter=Package()
    try:
        procs=[psutil.Process(),psutil.Process(worker.pid)]
        windows=part("physical",lambda:physical(j,procs,meter,q,scenes,price))
    finally:
        meter.close()
    parallel=part("parallel",lambda:overlap(j))
    from e41_online import lifetimes
    lives=part("lives",lambda:lifetimes(q))
    blob=encode(dict(meta=meta,q=q,scenes=scenes,windows=windows,parallel=parallel,
                     price=price,lives=lives,alloc=alloc))
    atomic(path/"raw.json",blob)
    print("SHA256",digest(blob),"seconds",round((clock()-start)/1e9,1))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["pilot","run","review","inspect","invest"])
    parser.add_argument("number",type=int,nargs="?",default=1)
    parser.add_argument("index",type=int,nargs="?",default=0)
    args=parser.parse_args()
    path=BASE/"e41"/str(args.number)
    if args.action in ("review","inspect","invest"):
        from e41_review import report
        return report(path,args.action,args.index)
    start=clock()
    path.mkdir(parents=True,exist_ok=True)
    with exclusive(BASE/"benchmark.lock"), Engine() as engine, subprocess.Popen(
            [WORKER],stdin=-1,stdout=-1) as worker:
        j=Jobs(engine,worker,path/"live.json")
        if args.action=="pilot":
            pilot(j)
        else:
            campaign(path,j,worker,start)
        worker.stdin.close()
        if worker.wait(timeout=10):
            raise RuntimeError("worker")


if __name__=="__main__":
    main()
