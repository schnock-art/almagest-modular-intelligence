"""Checkpointed A4.1 trials. Only the evaluator sees the generating relationship."""
import argparse
import json
import random
from statistics import median
import subprocess
from time import perf_counter_ns as clock,process_time_ns
import a3
from a4 import BIN
from a4_tasks import wire
from a41_core import compile_table,bit,investigate,DOMAIN
from a41_panels import active,boundaries,quality,absence,retention,histories
from a41_extra import service,hierarchy,numerical,external
from m314_store import BASE,ROOT,exclusive,signature,save,read,digest,encode,atomic
from e4 import Package,observe,psutil

COUNT=32


def calibrate():
    result={}
    for n in [4,72]:
        times=[]
        for i in range(20):
            start=clock()
            if numerical(i%13,n)!=i%13:
                raise ValueError("measurement")
            times.append(clock()-start)
        result[str(n)]=median(times[2:])
    return result


def block(seed,table,rules,call,prices):
    start=clock()
    cpu=process_time_ns()
    def execute(j,i):
        return int(call("execute",[rules[j],[wire(DOMAIN[i],"live")]])[1][0]["Ok"])
    out=dict(seed=seed,active=active(seed,table),cuts=boundaries(seed+300),proof=quality(seed+600,table),
             absence=absence(seed+900,table),retain=retention(seed+1200,table),histories=histories(seed+1500,table,execute),
             compose=hierarchy(seed+1800,table,rules,call),service=service(seed+2100,table,prices))
    out["wall"]=clock()-start
    out["driver_cpu"]=process_time_ns()-cpu
    return out


def meters(table):
    meter=Package()
    out={}
    try:
        for p in random.Random(108001).sample(["counter","rotate","passive","price"],4):
            def batch():
                start=clock()
                n=success=queries=0
                while clock()-start<180_000_000:
                    for j,m in enumerate(table):
                        def buy(i):
                            return bit(m,numerical(i,72 if i%3==0 else 4))
                        r=investigate(table,[],list(range(13)),p,buy,[5 if i%3==0 else 1 for i in range(13)])
                        success+=r["ids"]==[j]
                        n+=1
                        queries+=len(r["path"])
                return n,success,queries
            raw,(n,success,queries)=observe(batch,[psutil.Process()],meter)
            out[p]=dict(raw,n=n,success=success,queries=queries)
    finally:
        meter.close()
    return out


def campaign(path,pilot):
    with exclusive(BASE/"benchmark.lock"),subprocess.Popen([BIN],stdin=-1,stdout=-1) as worker:
        call=a3.rpc(worker)
        start=clock()
        table,rules=compile_table(call)
        if pilot:
            prices=calibrate()
            b=block(107000,table,rules,call,prices)
            print("seconds",(clock()-start)/1e9,"payload",len(encode(b)),"calibration",prices,
                  "active",len(b["active"]),"hierarchy",b["compose"]["arms"])
            return
        meta=dict(code=signature(["experiments/"+n+".py" for n in
            ("a41","a41_panels","a41_core","a41_extra","a4","a4_tasks","a3","b1","b1_registry")]+
            ["docs/a41-protocol.md"]),worker=digest(BIN.read_bytes()))
        key=digest(encode(meta))
        path.mkdir(exist_ok=True,parents=True)
        def part(k,fn):
            p=path/(k+".bin")
            if not p.exists():
                if clock()-start>600_000_000_000:
                    raise TimeoutError("study limit")
                save(p,key+k,fn())
            return read(p,key+k)
        prices=part("prices",calibrate)
        part("space",lambda:[table,rules])
        for j in range(COUNT):
            part(str(j),lambda j=j:block(109000+j,table,rules,call,prices))
        part("energy",lambda:meters(table))
        part("external",lambda:external(call))
        record=encode(dict(meta=meta,parts={p.name:digest(p.read_bytes()) for p in sorted(path.glob("*.bin"))}))
        atomic(path/"manifest.json",record)
        print("seconds",(clock()-start)/1e9,"bytes",sum(p.stat().st_size for p in path.glob("*.bin")),digest(record))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices="pilot run review trace inspect boundary evidence retain cost history hierarchy".split())
    p.add_argument("number",type=int,nargs="?",default=1)
    p.add_argument("case",nargs="?",default=None)
    p.add_argument("--block",type=int,default=0)
    p.add_argument("--index",type=int,default=0)
    args=p.parse_args()
    path=BASE/"a41"/str(args.number)
    if args.action in ("run","pilot"):
        campaign(path,args.action=="pilot")
    else:
        from a41_review import report
        report(path,args)


if __name__=="__main__":
    main()
