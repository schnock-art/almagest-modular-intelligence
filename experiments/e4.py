"""E4 controller. Run from the release CLI in the pinned M4 environment."""
import argparse
import json
import platform
import random
import subprocess
import sys
from statistics import median
from time import perf_counter_ns as now

from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature
from e4_blind import diagnose
from e4_jobs import CASES, NAMES, WORKER, AMI, Jobs, counts, options
from e4_looks import POLICIES, replay
from a2_freeze import Engine
from e1_energy import Package
import psutil


def freeze(blocks):
    if len(blocks)!=3:
        raise ValueError("calibration only")
    out={}
    rng=random.Random(74831)
    for name in NAMES:
        rows=[b[name] for b in blocks]
        start=now()
        ids=list(counts(name))+options(name)
        rng.shuffle(ids)
        hide={k:str(i) for i,k in enumerate(ids)}
        trace=[(r["trace"]["ns"],{hide[k]:r["trace"]["stages"][k]
                                  for k in ids if k in counts(name)}) for r in rows]
        freq={hide[k]:counts(name)[k] for k in ids if k in counts(name)}
        trials={hide[k]:[(r["base"]["ns"],r[k]["ns"],r[k]["ok"]) for r in rows]
                for k in ids if k in options(name)}
        cost=sum(r["ns"] for row in rows for r in row.values())
        order=list(freq)
        rng.shuffle(order)
        d=diagnose(trace,freq,trials,order,cost)
        elapsed=now()-start
        for key in ("share","forecasts"):
            d[key]={ids[int(k)]:v for k,v in d[key].items()}
        for key in ("call","trial","invest"):
            if d[key] is not None:
                d[key]=ids[int(d[key])]
        d["rank"]=[ids[int(k)] for k in d["rank"]]
        d["controls"]={k:ids[int(v)] for k,v in d["controls"].items()}
        d.update(diagnosis_ns=elapsed,investment_ns=cost+elapsed)
        if d["invest"] and d["forecasts"][d["invest"]]["saved_ns"]*100<=cost+elapsed:
            d["invest"]=None
        out[name]=d
    return out


def observe(fn,procs,meter):
    def cpu():
        return sum(sum(p.cpu_times()[:2]) for p in procs)
    c=cpu()
    lo=meter.read() if meter else None
    start=now()
    data=fn()
    wall=now()-start
    hi=meter.read() if meter else None
    return dict(ns=wall,cpu_s=cpu()-c,lo=lo,hi=hi,
                peak=[p.memory_info().peak_wset for p in procs]),data


def block(jobs,procs,meter,b,price):
    rng=random.Random(74000+b)
    hold=b>=3
    schedule=[(name,k) for name in NAMES for k in (
        ["base","trace"]+options(name)+(["omit-"+s for s in counts(name,True)] if hold else []))]
    if hold:
        schedule.extend(("looks",p) for p in POLICIES)
    rng.shuffle(schedule)
    result={}
    for name,k in schedule:
        if name=="looks":
            r,scenes=observe(lambda: replay(jobs,k,price),procs,meter)
            r.update(scenes=scenes)
        else:
            r,(stages,nested,ok)=observe(lambda: jobs.run(name,k,hold),procs,meter)
            if ok==(k=="corrupt") or sum(stages.values())>r["ns"]:
                raise ValueError((name,k,ok))
            r.update(stages=stages,nested=nested,ok=ok)
        result.setdefault(name,{})[k]=r
    return result


def physical(jobs,procs,meter,b):
    # Independent longer windows. No effect on diagnostic inputs.
    schedule=[(name,k) for name in NAMES for k in ["base"]+options(name)[:-2]]
    schedule.extend((name,"kernel") for name in ("tiny","dense"))
    random.Random(75000+b).shuffle(schedule)
    out={}
    for name,k in schedule:
        def batch():
            start=now()
            for i in range(1,5001):
                if k=="kernel":
                    _,width,stages,_=CASES[name]
                    jobs.rpc("probe",[98,width,"kernel",stages["fresh"]])
                elif not jobs.run(name,k,True)[2]:
                    raise ValueError("invalid batch")
                if now()-start>=120_000_000:
                    return i
            raise ValueError("batch too short")
        row,n=observe(batch,procs,meter)
        row["jobs"]=n
        out.setdefault(name,{})[k]=row
    return out


def run(path):
    path.mkdir(parents=True,exist_ok=True)
    import a11
    start=now()
    coverage,allocations=a11.preflight()
    files=["experiments/"+m+".py" for m in
           ("e4","e4_blind","e4_jobs","e4_looks","a2_audit","a2_freeze","e1_energy")]
    meta=dict(host=digest(platform.node().encode()),system=platform.platform(),
              python=sys.version,cores=psutil.cpu_count(False),threads=psutil.cpu_count(),
              ram=psutil.virtual_memory().total,source=signature(files+["docs/e4-protocol.md",
              "perception/engine.py","perception/sources.py"]),
              builds={p.name:digest(p.read_bytes()) for p in (AMI,WORKER,a11.ALLOC)})
    try:
        meter=Package()
    except OSError:
        meter=None
    meta["meter"]=bool(meter)
    key=digest(encode(meta))
    blocks=[]
    try:
        cold=now()
        with Engine() as engine, subprocess.Popen([WORKER],stdin=-1,stdout=-1) as worker:
            jobs=Jobs(engine,worker,path/"live.json")
            setup=now()-cold
            procs=[psutil.Process(),psutil.Process(worker.pid)]
            for name in NAMES:
                jobs.run(name,"base",False)
            price=None
            for b in range(10):
                if now()-start>1800_000_000_000:
                    raise TimeoutError("budget")
                if b==3:
                    checkpoint=path/"decision.bin"
                    if not checkpoint.exists():
                        save(checkpoint,key,dict(decisions=freeze(blocks),setup_ns=setup,
                                                 calibration=digest(encode(blocks))))
                    frozen=read(checkpoint,key)
                    if frozen["calibration"]!=digest(encode(blocks)):
                        raise ValueError("changed calibration")
                    price=median(r["boundary"]["base"]["ns"] for r in blocks)
                p=path/f"{b}.bin"
                if not p.exists():
                    save(p,key+str(b),block(jobs,procs,meter,b,price))
                blocks.append(read(p,key+str(b)))
            windows=[]
            for b in range(3):
                p=path/f"meter-{b}.bin"
                if not p.exists():
                    save(p,key+"meter"+str(b),physical(jobs,procs,meter,b))
                windows.append(read(p,key+"meter"+str(b)))
            worker.stdin.close()
            if worker.wait(timeout=10):
                raise RuntimeError("worker failed")
        blob=encode(dict(meta=meta,allocations=allocations,blocks=blocks,windows=windows,**frozen))
        atomic(path/"raw.json",blob)
        print("records",digest(blob))
    finally:
        if meter:
            meter.close()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["run","review","invest","inspect"])
    p.add_argument("number",type=int,choices=range(1,10000),metavar="RUN")
    p.add_argument("case",nargs="?",choices=NAMES+["looks"])
    args=p.parse_args()
    path=BASE/"e4"/str(args.number)
    if args.action=="run":
        with exclusive(BASE/"benchmark.lock"):
            run(path)
        return
    from e4_review import report
    report(path,args.action,args.case)


if __name__=="__main__":
    main()
