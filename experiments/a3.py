"""Local frozen-transfer campaign and CLI. All target labels remain here."""
import argparse
from contextlib import ExitStack
import json
import random
import subprocess
from time import perf_counter_ns as clock
from statistics import median

from e4 import BASE, ROOT, Package, observe, psutil
from m314_store import atomic, digest, encode, exclusive, read, save, signature
from a3_tasks import GROUPS,METHODS,history,reference,targets,authored

BIN=ROOT/"target/release/a3.exe"


def rpc(worker):
    def call(cmd,payload):
        worker.stdin.write(encode([cmd,payload])+b"\n")
        worker.stdin.flush()
        return json.loads(worker.stdout.readline())
    return call


def acquire(call,h):
    data=call("source",h)
    if data.pop("answers")!=reference(h):
        raise ValueError("source oracle")
    return data


def run(call,method,panel):
    questions=[r["problem"] for r in panel]
    if method=="authored":
        questions=[authored(q) if row["level"]>=2 else q for row,q in zip(panel,questions,strict=True)]
    ns,results=call("evaluate",[method,questions])
    routes=[]
    for r,t in zip(results,panel,strict=True):
        if t["expected"] is None:
            if "Err" not in r:
                raise ValueError(("negative transfer",method,t["kind"]))
            routes.append([])
        else:
            if r.get("Ok",{}).get("answer")!=t["expected"]:
                raise ValueError((method,t["kind"],r))
            routes.append(r["Ok"]["choices"])
    return dict(ns=ns,routes=routes,results=results)


def short(result):
    return {k:v for k,v in result.items() if k!="results"}


def timed(call,m,qs,n):
    return call("direct",[qs,n]) if m=="direct" else call("bench",[m,qs,n])


def block(call,seed,loops):
    rng=random.Random(seed)
    panel=targets(seed)
    shared=[r for r in panel if r["kind"]=="shared"]
    qs=[r["problem"] for r in shared]
    order=rng.sample(range(len(GROUPS)),len(GROUPS))
    populations={}
    for i in order:
        h=history(seed,i)
        data=acquire(call,h)
        data["snapshot"]=call("save",i)
        data["warm"]=short(run(call,"hybrid",panel))
        data["restore"]=call("load",i)
        data["cold"]=run(call,"hybrid",panel)
        populations[GROUPS[i]]=data
    def transplant(recipient,donor):
        call("load",recipient)
        call("load",donor)
        return short(run(call,"hybrid",panel))
    controls={}
    for i in (0,1):
        for name,j in [("swap",1-i),("clear",5),("restore",i),("clone",i)]:
            controls[f"{name}{i}"]=transplant(i,j)
        h=history(seed,i)
        for name,subset in [
            ("reverse",h[::-1]),("subset",[s for s in h if s["example"]["goal"]=="closed"]),
            ("small",[s for s in h if s["example"]["goal"]=="closed" and s["example"]["revision"]==1][:4]),
            ("irrelevant",[s for s in h if s["example"]["goal"]!="closed"])]:
            acquire(call,subset)
            controls[f"{name}{i}"]=short(run(call,"hybrid",panel))
    for i in range(5):
        for limit,bounds in [("bytes",[4096,2**60]),("expense",[100000,12000])]:
            call("load",i)
            stats=call("limit",bounds)
            controls[limit+str(i)]=dict(short(run(call,"hybrid",panel)),stats=stats)
    h=history(seed,4)
    for name,subset in [("redundant",h[:1]),("noise",h[:4]),("diverse",h)]:
        if name=="diverse":
            rows=h
        else:
            # Duplicate provenance, distinct record keys. No independent votes.
            valid=[r for r in h if r["example"]["revision"]==1]
            first=next(r for r in valid if r["example"]["goal"]=="closed")
            distract=next(r for r in valid if r["example"]["goal"]!="closed")
            rows=[dict(first if name=="redundant" or i<4 else distract,id=f"copy-{i}") for i in range(36)]
        acquire(call,rows)
        controls[name]=short(run(call,"hybrid",panel))
    call("load",4)
    methods={m:run(call,m,panel) for m in rng.sample(METHODS,len(METHODS))}
    timings=[]
    for _ in range(3):
        batch={}
        for m in rng.sample(["direct","compiler","hybrid","constraint","authored"],5):
            requests=[authored(q) for q in qs] if m=="authored" else qs
            ns,check=timed(call,m,requests,loops)
            if check!=sum(shared[i%len(qs)]["expected"]=="true" for i in range(loops)):
                raise ValueError("batch")
            batch[m]=ns/loops
        timings.append(batch)
    # Source-domain sanity only, never included in unfamiliar target estimates.
    example=next(x["example"] for x in h if x["example"]["goal"]=="closed" and x["example"]["revision"]==1)
    current=dict(example,ports=[2,11,12],evidence="new-source")
    sanity=call("evaluate",["identity",[dict(observation="control",clauses=[c],budget=32)
                                        for c in (example,current)]])[1]
    return dict(seed=seed,sanity=sanity,populations=populations,controls=controls,methods=methods,timings=timings)


def physical(call,worker):
    rng=random.Random(98372)
    procs=[psutil.Process(worker.pid),psutil.Process()]
    meter=Package()
    try:
        h=history(97001,4)
        acquire(call,h)
        qs=[r["problem"] for r in targets(97001) if r["kind"]=="shared"]
        out={}
        for m in rng.sample(["direct","compiler","hybrid","constraint"],4):
            def window():
                start=clock()
                n=0
                while clock()-start<150_000_000:
                    timed(call,m,qs,2400)
                    n+=2400
                return n
            r,n=observe(window,procs,meter)
            out[m]=dict(r,n=n)
        scaling=[]
        s=next(v for v in h if v["recipe"]=="box" and v["example"]["revision"]==1)
        d=next(v for v in h if v["example"]["goal"]=="precedes")
        d=dict(d,example=dict(d["example"],revision=0))
        for size in [10,100,1000,10000,100000]:
            build=call("scale",[s,d,size])
            modes={}
            for m in ["hybrid","constraint"]:
                n=max(3,120000//size)
                r,values=observe(lambda:timed(call,m,qs,n),procs,meter)
                modes[m]=dict(r,inner=values[0]/n,n=n)
            scaling.append(dict(size=size,build=build,modes=modes))
        return dict(arms=out,scale=scaling)
    finally:
        meter.close()


def campaign(path,pilot):
    from a3_external import clevr,documents
    with ExitStack() as stack:
        stack.enter_context(exclusive(BASE/"benchmark.lock"))
        w=stack.enter_context(subprocess.Popen([BIN],stdin=-1,stdout=-1))
        call=rpc(w)
        start=clock()
        if pilot:
            d=block(call,97001,240)
            print("ms",(clock()-start)/1e6,"bytes",len(encode(d)),d["timings"][1])
            return
        meta=dict(src=signature(["experiments/"+x+".py" for x in ("a3","a3_tasks","a3_external","b1","b1_registry")]+
                                ["docs/a3-protocol.md"]),worker=digest(BIN.read_bytes()))
        key=digest(encode(meta))
        def part(k,fn):
            p=path/(k+".bin")
            if clock()-start>900e9:
                raise TimeoutError("budget")
            if not p.exists():
                save(p,key+k,fn())
            return read(p,key+k)
        blocks=[part(str(i),lambda:block(call,98300+i,1200)) for i in range(32)]
        meters=part("meters",lambda:physical(call,w))
        external=part("external",lambda:dict(clevr=clevr(call),doclaynet=documents(call,history(97001,4))))
        blob=encode(dict(meta=meta,blocks=blocks,meters=meters,external=external))
        atomic(path/"raw.json",blob)
        print("seconds",(clock()-start)/1e9,"bytes",len(blob),"digest",digest(blob))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["pilot","run","review","compare","discover","map","validate",
                                     "execute","trace","search","related","explain"])
    p.add_argument("number",type=int,nargs="?",default=1)
    p.add_argument("index",type=int,nargs="?",default=2)
    p.add_argument("history",choices=GROUPS,nargs="?",default="spatial")
    p.add_argument("--block",type=int,default=0)
    args=p.parse_args()
    path=BASE/"a3"/str(args.number)
    if args.action in ("run","pilot"):
        campaign(path,args.action=="pilot")
    else:
        from a3_review import report
        report(path,args)


if __name__=="__main__":
    main()
