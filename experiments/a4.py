"""A4 + R4. Separate study worker, generator, scorer and local evidence partitions."""
import argparse
import json
import random
import subprocess
from contextlib import ExitStack
from statistics import median
from time import perf_counter_ns as now

import a3
from a4_tasks import (FAMILIES,tasks,nearest,structural,attack,challenges,wire,episode,ORDERS)
from a4_active import POLICIES,HISTORIES,trajectory,revision
from e4 import Package,observe,psutil
from m314_store import ROOT,BASE,atomic,encode,digest,exclusive,save,read,signature

BIN=ROOT/"target/release/a4.exe"
MODES="fresh semantic combined compiled manual".split()
KINDS="replay shared derived prediction selected".split()
COUNT=24


def require(test):
    if not test:
        raise ValueError("A4 gate failed")


def execute(call,rule,qs):
    ns,results=call("execute",[rule,qs])
    return ns,[r["Ok"] for r in results]


def evaluate(call,seed,k):
    start=now()
    rows,qs,truth,canonical=tasks(seed,k)
    setup=now()-start
    fit=call("fit",[rows,False])
    r=fit["record"]
    before=now()
    lookup=nearest(rows,canonical)
    knn_ns=now()-before
    ranked=structural(rows,canonical,lookup)
    safe=r["status"]=="validated" and len(r["surviving"])==1
    ns,outputs=execute(call,r["candidate"],qs)
    if safe:
        require(outputs==truth)
    bad=call("execute",[r["candidate"],challenges(qs[0])])[1]
    require(all("Err" in z for z in bad))
    return dict(fit=fit,safe=safe,outputs=outputs,nearest=lookup,ranked=ranked,ns=ns,knn_ns=knn_ns,
                generate_ns=setup,refusals=[r["Err"] for r in bad],episode_bytes=len(encode(rows)))


def workload():
    # Cover every weak ordering in the source. Discovery receives no target formula.
    return [episode("l"+str(i),v,min(v[0],v[1])==v[0] and max(v[1],v[2])==v[2],i>=27)
            for i,v in enumerate(ORDERS+ORDERS[::3])]


def life(call,seed,rng,assoc):
    rows=workload()
    ref=call("fit",[rows,False])["record"]
    require(ref["status"]=="validated" and len(ref["surviving"])==1)
    manual=dict(first=dict(left=0,right=1,strict=False),second=dict(left=1,right=2,strict=False),either=False)
    targets=a3.targets(seed)[2:14]
    qs=[]
    for i,t in enumerate(targets):
        c=a3.authored(t["problem"])["clauses"][0]
        qs.append(wire([v*(10 if u=="cm" else 1) for v,u in zip(c["ports"],c["units"])],"x"+str(i)))
    truth=[r["expected"]=="true" for r in targets]
    require(execute(call,manual,qs)[1]==truth)
    a3.acquire(assoc,a3.history(seed,4))
    protected=a3.run(assoc,"hybrid",targets)
    times={}
    for n in [1,24,240]:
        table={p:[] for p in MODES}
        for _ in range(3):
            for p in rng.sample(MODES,len(MODES)):
                loops=max(1,240//n) if p!="fresh" else max(1,24//n)
                ns,check=call("life",[p,rows,qs,manual if p=="manual" else None,n,loops])
                require(check==loops*sum(truth[i%12] for i in range(n)))
                table[p].append(ns/loops)
        times[str(n)]=table
    times["a3_ns_per_call"]=a3.timed(assoc,"hybrid",[x["problem"] for x in targets],1200)[0]/1200
    return times


def topology(call,seed):
    # A numeric ordering becomes a reachability predictor only under a path contract.
    rows=[episode("g"+str(i),v,v[0]<=v[1],i>=27) for i,v in enumerate(ORDERS+ORDERS[:9])]
    rule=call("fit",[rows,False])["record"]["candidate"]
    n=random.Random(seed).randrange(5,10)
    pairs=[(i,j) for i in range(n) for j in range(n)]
    _,pred=execute(call,rule,[wire([u,v,n],"gq"+str(i),"rank") for i,(u,v) in enumerate(pairs)])
    results={}
    for name,edges in [("path",[(i-1,i) for i in range(1,n)]),
                       ("tree",[((i-1)//2,i) for i in range(1,n)])]:
        truth=[]
        for u,v in pairs:
            reached={u}
            for _ in range(n):
                reached.update([b for a,b in edges if a in reached])
            truth.append(v in reached)
        correct=sum(a==b for a,b in zip(pred,truth,strict=True))
        allowed=edges==[(i,i+1) for i in range(n-1)]
        require(not allowed or correct==len(pairs))
        results[name]=[len(pairs),correct,allowed]
    return results


def block(call,assoc,seed):
    space=call("space",None)
    rng=random.Random(seed+33)
    families=[evaluate(call,seed,k) for k in range(len(FAMILIES))]
    attacks={}
    for kind in KINDS+["observed"]:
        rows=attack(seed,kind)
        attacks[kind]=[call("fit",[rows,n]) for n in [False,True]]
    active={h:{p:trajectory(call,seed,space,h,p) for p in rng.sample(POLICIES,len(POLICIES))}
            for h in HISTORIES}
    return dict(seed=seed,families=families,attacks=attacks,active=active,
                topology=topology(call,seed),revision=revision(call,seed),life=life(call,seed,rng,assoc))


def external(call):
    from b1 import groups,registry,choose,prepare
    prepare("clevr")
    by=groups("clevr","val")
    m=registry("clevr")
    prior=set()
    for tier in ("regression","milestone"):
        prior.update(choose("clevr",tier,m,by,set())[0])
    prior.update(sorted(by.keys()-prior,key=lambda k:digest(encode(["clevr",98410,k])))[:192])
    keys=sorted(by.keys()-prior,key=lambda k:digest(encode(["a4",k])))[:256]
    require(len(keys)==256)
    def counts(i):
        scene=by[keys[i]][0][0]
        objects=scene["objects"]
        field,tokens=("color",["blue","red","gray"]) if i<64 else ("shape",["sphere","cube","cylinder"])
        return [sum(x[field]==t for x in objects) for t in tokens]
    rows=[episode("e"+str(i),counts(i),counts(i)[0]==counts(i)[1],i>=48) for i in range(64)]
    r=call("fit",[rows,False])
    test=[counts(i) for i in range(64,256)]
    truth=[abs(a-b)==0 for a,b,_ in test]
    ns,answers=execute(call,r["record"]["candidate"],[wire(v,"p"+str(i)) for i,v in enumerate(test)])
    return dict(manifest=digest(encode(keys)),fit=r,ns=ns,positives=sum(truth),total=len(test),
                correct=sum(x==y for x,y in zip(truth,answers)),answers=answers,truth=truth)


def physical(call,w):
    rows=workload()
    qs=[wire(x,str(i)) for i,x in enumerate(ORDERS)]
    manual=call("fit",[rows,False])["record"]["candidate"]
    meter=Package()
    out={}
    try:
        for p in random.Random(106500).sample(MODES,len(MODES)):
            def window():
                start=now()
                count=0
                while now()-start<160_000_000:
                    loops=2 if p=="fresh" else 20
                    ns,check=call("life",[p,rows,qs,manual if p=="manual" else None,240,loops])
                    require(check==loops*sum(qs[i%27]["values"]==sorted(qs[i%27]["values"]) for i in range(240)))
                    count+=240*loops
                return count
            r,n=observe(window,[psutil.Process(),psutil.Process(w.pid)],meter)
            out[p]=dict(r,tasks=n)
    finally:
        meter.close()
    return out


def campaign(path,pilot):
    with ExitStack() as stack:
        stack.enter_context(exclusive(BASE/"benchmark.lock"))
        w,a=[stack.enter_context(subprocess.Popen([p],stdin=-1,stdout=-1)) for p in (BIN,a3.BIN)]
        call,assoc=a3.rpc(w),a3.rpc(a)
        start=now()
        if pilot:
            r=block(call,assoc,105000)
            print("seconds",(now()-start)/1e9,"bytes",len(encode(r)),"space",len(call("space",None)),
                  "resolved",[x["safe"] for x in r["families"]])
            print("240 us",{k:median(v)/1000 for k,v in r["life"]["240"].items()})
            return
        meta=dict(sources=signature(["experiments/"+n+".py" for n in
            ("a4","a4_tasks","a4_active","a3","a3_tasks","b1","b1_registry")]+["docs/a4-protocol.md"]),
            workers=[digest(p.read_bytes()) for p in (BIN,a3.BIN)])
        key=digest(encode(meta))
        path.mkdir(exist_ok=True,parents=True)
        def part(name,fn):
            dest=path/(name+".bin")
            if not dest.exists():
                if now()-start>600_000_000_000:
                    raise TimeoutError("time cap")
                save(dest,key+name,fn())
            return read(dest,key+name)
        for i in range(COUNT):
            part(str(i),lambda i=i:block(call,assoc,106000+i))
        part("energy",lambda:physical(call,w))
        part("external",lambda:external(call))
        part("space",lambda:call("space",None))
        record=encode(dict(meta=meta,parts={p.name:digest(p.read_bytes()) for p in sorted(path.glob("*.bin"))}))
        atomic(path/"manifest.json",record)
        print("seconds",(now()-start)/1e9,"bytes",sum(p.stat().st_size for p in path.glob("*.bin")),digest(record))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices="pilot run review inspect discover validate explain revise trace list evidence compare".split())
    parser.add_argument("number",type=int,nargs="?",default=1)
    parser.add_argument("index",type=int,nargs="?",default=0)
    parser.add_argument("--block",type=int,default=0)
    parser.add_argument("--history",choices=HISTORIES,default="restricted")
    parser.add_argument("--policy",choices=POLICIES,default="counter")
    args=parser.parse_args()
    path=BASE/"a4"/str(args.number)
    if args.action in ("run","pilot"):
        campaign(path,args.action=="pilot")
    else:
        from a4_review import report
        report(path,args)


if __name__=="__main__":
    main()
