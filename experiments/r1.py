"""R1. Fresh CPU probes, then common replay. No evaluation labels in the worker protocol."""
import argparse
from contextlib import ExitStack
import json
import random
from statistics import median
import subprocess
from time import perf_counter_ns as clock

from e4 import BASE, ROOT, WORKER, Package, observe, psutil
from m314_store import atomic, digest, encode, exclusive, read, save, signature

BIN=ROOT/"target/release/r1.exe"
POLICIES="never once recompute decision identity conditions summary full exact fifo lru expiry bounded".split()
SCENARIOS="stable_negative stable_positive demand setup revision hardware silent reversal distractors recurrence".split()
HEADS=[("fresh","hand"),("fresh","reuse"),("capacity","capacity_cached"),("integral","integral_cached")]
TAILS=["plan","execute","rebind","template","convert","validate","lookup","candidates"]


def rpc(w,k,x):
    w.stdin.write(encode([k,x])+b"\n")
    w.stdin.flush()
    return json.loads(w.stdout.readline())


def bank(w,f,seed):
    rng=random.Random(seed+f)
    if seed==94500:
        pair=HEADS[f//8]
        tail=TAILS[f%8]
    else:
        pair=("constraints","constraints_cached")
        tail="check" if seed==93100 else "build"
    width=rng.choice([16,128,512,1024])
    n=rng.randint(300,600) if pair[0] in ("capacity","integral","constraints") else rng.randint(3000,6500)
    common=[98,width,tail,rng.randint(600,1200)]
    def job(op):
        start=clock()
        rpc(w,"probe",[98,width,op,n])
        rpc(w,"probe",common)
        return clock()-start
    for op in pair:
        job(op)
    blocks=[]
    for _ in range(2):
        times=[[],[]]
        for _ in range(3):
            for j in rng.sample([0,1],2):
                times[j].append(job(pair[j]))
        blocks.append(times)
    return dict(head=pair,n=n,common=common,blocks=blocks)


def generate(b,f,k,seed):
    rng=random.Random(seed+1000+100*f+k)
    change=rng.randint(8,13)
    steps=[]
    for t in range(24):
        late=t>=change
        work="-".join(b["head"])+"-"+b["common"][2]
        rev="v1"
        host="cpu"
        demand=rng.choice([3,5,8])
        setup=.4
        factor=1.
        if k==0:factor=2.6
        if k==1:factor=.55
        if k==2:demand,setup,factor=(20 if late else 1),2.,.55
        if k==3:setup,factor=(.05 if late else 8),.6
        if k in (4,5,6,7):
            factor=.35 if late!=(k==7) else 3.
            if k==4 and late:rev="v2"
            if k==5 and late:host="cpu-b"
        if k==8:
            idx=rng.choice([0,0,1,2,3,4,5,6])
            work+=str(idx)
            factor=.45 if idx%2 else 2.6
        if k==9:
            rev="v"+str((t//5)%2)
            factor=.55 if rev=="v0" else 2.
        noise=rng.uniform(.97,1.03)
        def costs(block):
            return [int(median(block[0])*noise),int(median(block[1])*noise*factor)]
        steps.append(dict(work=work,rev=rev,host=host,demand=demand,
                          setup=int(setup*median(b["blocks"][0][0])),valid=not(k==8 and idx==6),
                          repeats=[[int(a*noise),int(c*noise*factor)] for a,c in zip(*b["blocks"][0])],
                          probe=costs(b["blocks"][0]),service=costs(b["blocks"][1])))
    return dict(steps=steps,change=change)


def public(steps):
    return [{k:v for k,v in s.items() if k!="service"} for s in steps]


def cluster(w,m,f,seed):
    b=bank(w,f,seed)
    out=[]
    for k in range(10):
        row=generate(b,f,k,seed)
        x=public(row["steps"])
        order=random.Random(seed+100*f+k).sample(POLICIES,len(POLICIES))
        row["policies"]={p:rpc(m,p,x) for p in order}
        out.append(row)
    return dict(bank=b,rows=out)


def physical(worker,meter,example):
    proc=[psutil.Process(worker.pid),psutil.Process()]
    out={}
    for mode in ["recompute","summary","full","bounded"]:
        x=public(example["steps"])
        def batch():
            start=clock()
            for i in range(1,10001):
                rpc(worker,mode,x)
                if clock()-start>150e6:
                    return i
            raise TimeoutError("window")
        rec,count=observe(batch,proc,meter)
        out[mode]=dict(rec,count=count)
    return out


def collect(path,pilot):
    path.mkdir(exist_ok=True,parents=True)
    with ExitStack() as stack:
        stack.enter_context(exclusive(BASE/"benchmark.lock"))
        w,m=[stack.enter_context(subprocess.Popen([exe],stdin=-1,stdout=-1)) for exe in (WORKER,BIN)]
        start=clock()
        if pilot:
            for seed in (93100,93200):
                r=cluster(w,m,0,seed)
                print("pilot",seed,"cumulative ms",(clock()-start)/1e6,
                      "summary bytes",r["rows"][0]["policies"]["summary"]["peak"])
            print(rpc(m,"scale",[1000,10000]))
            return
        meta=dict(src=signature(["experiments/r1.py","docs/b1-r1-protocol.md"]),
                  binaries=[digest(p.read_bytes()) for p in (BIN,WORKER)])
        key=digest(encode(meta))
        def part(name,fn):
            p=path/(name+".bin")
            if clock()-start>900e9 or sum(v.stat().st_size for v in path.iterdir())>2**30:
                raise TimeoutError("R1 budget")
            if not p.exists():save(p,key+name,fn())
            return read(p,key+name)
        groups=[part(str(f),lambda:cluster(w,m,f,94500)) for f in range(32)]
        meter=Package()
        stack.callback(meter.close)
        windows=part("physical",lambda:physical(m,meter,groups[0]["rows"][2]))
        def scale(n):
            r,x=observe(lambda:rpc(m,"scale",[n,1000000]),[psutil.Process(m.pid)],meter)
            return dict(r,metrics=x)
        scaling=[part("scale"+str(n),lambda:scale(n)) for n in (10,100,1000,10000,100000)]
        blob=encode(dict(meta=meta,groups=groups,windows=windows,scaling=scaling))
        atomic(path/"raw.json",blob)
        print("seconds",(clock()-start)/1e9,"digest",digest(blob))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["pilot","run","review","trace"])
    p.add_argument("number",type=int,nargs="?",default=1)
    p.add_argument("index",type=int,nargs="?",default=0)
    p.add_argument("policy",choices=POLICIES,nargs="?",default="summary")
    a=p.parse_args()
    path=BASE/"r1"/str(a.number)
    if a.action in ("pilot","run"):
        return collect(path,a.action=="pilot")
    from r1_review import report
    report(path,a)


if __name__=="__main__":
    main()
