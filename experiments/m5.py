"""M5 release controller. Local checkpoint per paired lifetime block."""
from contextlib import ExitStack
import argparse
import json
import random
import subprocess
from time import perf_counter_ns as clock

import numpy as np
import r1
import a3
from e4 import Package, observe, psutil, WORKER
from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature
from m5_design import request, stream, replay, bill, POLICIES, REGIMES, REFRESH

BIN = ROOT/"target/release/m5.exe"
MODEL = ROOT/"target/m31/identity__fixed__continuous__cartesian__paired__relu64x2__11.json"
COUNT = 24


def block(seed, call, probe, assoc):
    rng = random.Random(seed+999)
    cells = {}
    for kind, policies in [("stable",["never","lru","copy"]), ("mixed",POLICIES[:5]),
                           ("cheap",["never","lru","threshold"]),
                           ("drift",POLICIES), ("small",POLICIES)]:
        def req(p, **args):
            return request(seed,"drift" if kind=="small" else kind,p,kind=="small",**args)
        results = {}
        for p in policies:
            r = call("run",req(p))
            results[p] = dict(stats=r["stats"],sum=r["sum"],times=[])
        for _ in range(3):
            for p in rng.sample(policies,len(policies)):
                r = call("run",req(p,loops=3))
                if r["sum"]!=results["never"]["sum"] or r["stats"]!=results[p]["stats"]:
                    raise ValueError("protected output or policy drift")
                results[p]["times"].append(r["ns"]/3)
        cells[kind] = results
    # Diagnostic reruns keep instrumentation out of the timing arms.
    traces = {}
    for kind,p in [("stable","lru"),("drift","adaptive"),("mixed","threshold")]:
        r = call("run",request(seed,kind,p,trace=True))
        if r["stats"]!=cells[kind][p]["stats"] or r["sum"]!=cells[kind][p]["sum"]:
            raise ValueError("trace changed decisions")
        traces[kind]=r["trace"]
    bank = r1.bank(probe,seed%24,seed)
    scenarios = {}
    for k in REGIMES:
        seq = stream(bank,seed,k)
        runs = {}
        for p in rng.sample(REFRESH,len(REFRESH)):
            rows = replay(seq,p)
            runs[p]=dict(rows=rows,cost=bill(seq,rows))
        scenarios[k]=runs
    a3.acquire(assoc,a3.history(seed,4))
    shared=a3.targets(seed)[2:14]
    controls={}
    for method in rng.sample(["compiler","hybrid","economy"],3):
        a3.run(assoc,method,shared)
        ns,total=a3.timed(assoc,method,[x["problem"] for x in shared],1200)
        if total!=100*sum(x["expected"]=="true" for x in shared):
            raise ValueError("A3 control")
        controls[method]=ns/1200
    return dict(seed=seed,cells=cells,bank=bank,scenarios=scenarios,traces=traces,a3=controls,
                memory=[r["slot"],r["history"]])


def supplements(call,worker):
    rng=random.Random(102001)
    graphs=[]
    for n in (16,64,112):
        edges=[[rng.randrange(n),rng.randrange(n)] for _ in range(2*n)]
        graphs.append([n,edges,call("graph",[n,edges,10])])
    latent=[]
    if MODEL.is_file():
        model=json.loads(MODEL.read_bytes())
        for _ in range(12):
            x=[rng.uniform(-1,1) for _ in range(4)]
            latent.append([x,call("latent",[model,x,1000])])
    physical={}
    procs=[psutil.Process(),psutil.Process(worker.pid)]
    try:
        meter=Package()
    except (ValueError,OSError,RuntimeError):
        meter=None
    try:
        for kind in ["stable","mixed"]:
            for p in rng.sample(["never","lru","threshold"],3):
                q=request(102001,kind,p,loops=30)
                def window():
                    start=clock()
                    count=0
                    while clock()-start<180_000_000:
                        call("run",q)
                        count+=q["loops"]
                    return count
                readings,n=observe(window,procs,meter)
                physical[kind+"_"+p]=dict(readings,n=n,tasks=n*len(q["jobs"]))
    finally:
        if meter:
            meter.close()
    return dict(graphs=graphs,latent=latent,physical=physical)


def campaign(path,pilot):
    with ExitStack() as stack:
        stack.enter_context(exclusive(BASE/"benchmark.lock"))
        worker,probe,assoc=[stack.enter_context(subprocess.Popen([exe],stdin=-1,stdout=-1))
                            for exe in (BIN,WORKER,a3.BIN)]
        call=a3.rpc(worker)
        start=clock()
        from m5_history import trajectory
        if pilot:
            b=block(99001,call,probe,a3.rpc(assoc))
            split=clock()
            h=trajectory(a3.rpc(assoc),99001,True)
            print("block seconds",(split-start)/1e9,"bytes",len(encode(b)),
                  "history seconds",(clock()-split)/1e9,"rows",len(h))
            print({k:{p:round(np.median(v["times"])/1000) for p,v in b["cells"][k].items()}
                   for k in ("stable","mixed","drift")})
            return
        meta=dict(code=signature(["experiments/"+x+".py" for x in
            ("m5","m5_design","m5_history","a3","a3_tasks","r1")]+["docs/m5-protocol.md"]),
            bins=[digest(p.read_bytes()) for p in (BIN,WORKER,a3.BIN)],
            model=digest(MODEL.read_bytes()) if MODEL.is_file() else None)
        key=digest(encode(meta))
        path.mkdir(parents=True,exist_ok=True)
        def part(name,fn):
            dest=path/(name+".bin")
            if not dest.exists():
                if clock()-start>900_000_000_000:
                    raise TimeoutError("study time cap")
                save(dest,key+name,fn())
            return read(dest,key+name)
        blocks=[part(str(i),lambda i=i:block(101000+i,call,probe,a3.rpc(assoc))) for i in range(COUNT)]
        extra=part("extra",lambda:supplements(call,worker))
        histories=[part("h"+str(i),lambda i=i:trajectory(a3.rpc(assoc),103000+i,False))
                   for i in range(6)]
        manifest=dict(meta=meta,parts={p.name:digest(p.read_bytes()) for p in sorted(path.glob("*.bin"))})
        atomic(path/"manifest.json",encode(manifest))
        print(len(blocks),len(histories),len(extra),"seconds",(clock()-start)/1e9,
              "bytes",sum(p.stat().st_size for p in path.glob("*.bin")),digest(encode(manifest)))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["pilot","run","review","compare","trace","history"])
    parser.add_argument("number",type=int,nargs="?",default=1)
    parser.add_argument("kind",nargs="?",default="drift")
    parser.add_argument("index",type=int,nargs="?",default=0)
    parser.add_argument("--block",type=int,default=0)
    args=parser.parse_args()
    path=BASE/"m5"/str(args.number)
    if args.action in ("pilot","run"):
        campaign(path,args.action=="pilot")
    else:
        from m5_review import report
        report(path,args)


if __name__=="__main__":
    main()
