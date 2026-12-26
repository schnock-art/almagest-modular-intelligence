"""A2 matched release controller on Windows. Freeze and audit first."""
import json
import platform
import random
import subprocess
import sys
import time

import psutil
from a2_freeze import AMI, BASE, ROOT, TASKS, PAIRS, Engine, render, encode
from a2_audit import audit
from e1_energy import Package
from m314_store import atomic, digest, exclusive, read, save, signature

BIN = ROOT/"target/release/a2-bench.exe"
ROUTES = ["fixed","fresh","reuse","text"]
# Multiples of the 11 admitted observations in the registered run.
COUNTS = dict(fixed=165000,fresh=132000,reuse=165000,text=22000,
              compile=440000,adapt=165000,bind=165000,execute=990000,
              rebuild=132000,encode=132000,parse=33000,present=440000)


def schedule(b):
    cells = [(q,m,stream,n) for q in TASKS for m,n in COUNTS.items()
             for stream in ([False,True] if m in ROUTES else [False])]
    random.Random(63000+b).shuffle(cells)
    return cells


def collect(b,worker,meter):
    proc = psutil.Process(worker.pid)
    rows = []
    for cell in schedule(b):
        worker.stdin.write(encode(cell)+b"\n")
        worker.stdin.flush()
        if worker.stdout.readline().strip()!=b"ready":
            raise RuntimeError("worker preflight")
        t=time.perf_counter_ns()
        lo=meter.read()
        worker.stdin.write(b"go\n")
        worker.stdin.flush()
        values=json.loads(worker.stdout.readline())
        hi=meter.read()
        elapsed=time.perf_counter_ns()-t
        if not 0 < lo < hi or not 0 < values[0] <= elapsed:
            raise ValueError(cell)
        rows.append([*cell,*values,lo,hi,elapsed,proc.memory_info().rss])
    return rows


def end_to_end(b,engine,directory,meter):
    # One shared acquisition per block, charged once to each pipeline.
    path=directory/"live.json"
    lo=meter.read()
    t=time.perf_counter_ns()
    observations=[render(engine,i,a,v) for i,(a,v) in enumerate(PAIRS)]
    elapsed=time.perf_counter_ns()-t
    hi=meter.read()
    if observations!=json.loads((directory/"actual.json").read_bytes()) or hi<=lo:
        raise ValueError("unmatched acquisition")
    jobs=[(q,r) for q in TASKS for r in ROUTES]
    random.Random(63000+b).shuffle(jobs)
    out=[]
    ref={}
    for q,r in jobs:
        start=meter.read()
        t=time.perf_counter_ns()
        path.write_bytes(encode(observations))
        response=json.loads(subprocess.check_output([AMI,"a2","batch",q,path,r]))
        wall=time.perf_counter_ns()-t
        end=meter.read()
        if response!=ref.setdefault(q,response) or len(response)!=len(PAIRS) or end<start:
            raise ValueError("batch mismatch")
        out.append([q,r,wall,start,end])
    return [elapsed,lo,hi,out]


def main(number):
    directory=BASE/"a2"/str(number)
    with exclusive(BASE/"benchmark.lock"):
        audit(directory)
        stream=directory/"stream.json"
        meta=dict(host=digest(platform.node().encode()),os=platform.platform(),
                  worker=digest(BIN.read_bytes()),ami=digest(AMI.read_bytes()),
                  inputs=digest(stream.read_bytes()),actual=digest((directory/"actual.json").read_bytes()),
                  sources=signature(["docs/a2-protocol.md","experiments/a2.py","experiments/a2_audit.py",
                                   "experiments/a2_freeze.py","experiments/e1_energy.py"]))
        key=digest(encode(meta))
        blocks=[]
        meter=Package()
        try:
            with Engine() as engine, subprocess.Popen([BIN,stream],stdin=subprocess.PIPE,
                                                      stdout=subprocess.PIPE) as worker:
                render(engine,100,162,356)
                for b in range(12):
                    path=directory/f"block-{b}.bin"
                    if not path.exists():
                        save(path,key+str(b),[collect(b,worker,meter),end_to_end(b,engine,directory,meter)])
                    block=read(path,key+str(b))
                    if [tuple(r[:4]) for r in block[0]]!=schedule(b):
                        raise ValueError("order")
                    blocks.append(block)
                worker.stdin.close()
                if worker.wait(timeout=10):
                    raise RuntimeError("worker")
            blob=encode(dict(meta=meta,blocks=blocks))
            atomic(directory/"records.json",blob)
            print(directory,digest(blob))
        finally:
            meter.close()


if __name__=="__main__":
    main(sys.argv[1])
