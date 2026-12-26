"""Unscaled live service supplement. Same prefix processing for all arms."""
from contextlib import ExitStack
import json
import random
from statistics import median
import subprocess
import sys
from time import perf_counter_ns as clock

from r1 import BASE, BIN, WORKER, Package, observe, psutil, rpc, exclusive, atomic, encode


def session(w,m,b,policy,rng):
    def job(index):
        start=clock()
        rpc(w,"probe",[98,b["common"][1],b["head"][index],b["n"]])
        rpc(w,"probe",b["common"])
        return clock()-start
    history=[]
    enabled=0
    for t in range(16):
        trial=policy=="recompute" or (policy=="summary" and t==0)
        if trial:
            pairs=[]
            for _ in range(3):
                times={i:job(i) for i in rng.sample([0,1],2)}
                pairs.append([times[0],times[1]])
        elif policy=="never":
            pairs=[[0,0]]*3
        history.append(dict(work="live",rev="v1",host="cpu",demand=4,setup=0,valid=True,
                            probe=list(map(median,zip(*pairs))),repeats=pairs))
        _,on,paid,_,_=rpc(m,policy,history)["actions"][-1]
        if bool(paid)!=trial or on!=(policy!="never" and history[-1]["probe"][1]<history[-1]["probe"][0]):
            raise ValueError("policy mismatch")
        enabled+=on
        for _ in range(4):
            job(int(on))
    return enabled


def main(path):
    groups=json.loads((path/"raw.json").read_bytes())["groups"]
    rng=random.Random(94844)
    arms=["never","recompute","summary"]
    start=clock()
    records=[]
    with ExitStack() as stack:
        stack.enter_context(exclusive(BASE/"benchmark.lock"))
        w,m=[stack.enter_context(subprocess.Popen([exe],stdin=-1,stdout=-1)) for exe in (WORKER,BIN)]
        procs=[psutil.Process(),psutil.Process(w.pid),psutil.Process(m.pid)]
        meter=Package()
        stack.callback(meter.close)
        for block in range(3):
            for f in rng.sample([0,7,8,15,16,23,24,31],8):
                for p in rng.sample(arms,3):
                    if clock()-start>180e9:raise TimeoutError("budget")
                    r,on=observe(lambda:session(w,m,groups[f]["bank"],p,rng),procs,meter)
                    energy=(r["hi"]-r["lo"])*3.6e-9 if r["ns"]>=1e8 and r["hi"]>r["lo"] else None
                    records.append(dict(block=block,f=f,policy=p,on=on,energy=energy,**r))
            atomic(path/"live.json",encode(records))
    for p in arms:
        cells=[r for r in records if r["policy"]==p]
        j=[r["energy"] for r in cells if r["energy"]]
        print(p,sum(r["ns"] for r in cells)/1e9,sum(r["cpu_s"] for r in cells),len(j),sum(j),sum(r["on"] for r in cells))


if __name__=="__main__":
    main(BASE/"r1"/str(int(sys.argv[1])))
