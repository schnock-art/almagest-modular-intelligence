"""A1.1 Windows release study. A run number is an immutable configuration."""
import argparse
import json
import platform
import random
import subprocess
import time

import psutil
from e1_energy import Package
from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature

BIN = ROOT/"target/release/a11-bench.exe"
ALLOC = ROOT/"target/release/a11-alloc.exe"
LEVELS = [22, 40, 60, 98]
STAGES = dict(build=[1200,500,300,180], lookup=[4000]*4, candidates=[4000,2200,1100,600],
              check=[3600]*4, plan=[1000]*4, execute=[1800]*4, template=[180]*4, rebind=[110]*4)
VECTOR = dict(kernel=[4000,1200], hand=[3000,120], convert=[900,280],
              validate=[2200,120], fresh=[500,95], reuse=[1000,530])


def schedule(block):
    cells = [(size,0,mode,counts[i]*1000) for i,size in enumerate(LEVELS)
             for mode,counts in STAGES.items()]
    cells.extend((98,n,mode,counts[i]*1000) for i,n in enumerate([3,1024])
                 for mode,counts in VECTOR.items())
    random.Random(64100+block).shuffle(cells)
    return cells


def collect(worker, meter, b):
    proc = psutil.Process(worker.pid)
    rows = []
    for cell in schedule(b):
        worker.stdin.write(encode(cell)+b"\n")
        worker.stdin.flush()
        if worker.stdout.readline().strip()!=b"ready":
            raise RuntimeError("preflight")
        t = time.perf_counter_ns()
        lo = meter.read()
        worker.stdin.write(b"go\n")
        worker.stdin.flush()
        wall,storage,candidates,_ = json.loads(worker.stdout.readline())
        hi = meter.read()
        outer = time.perf_counter_ns()-t
        if not (0 < lo < hi and 0 < wall <= outer):
            raise ValueError((cell,lo,hi,wall,outer))
        rows.append([*cell,wall,lo,hi,outer,proc.memory_info().rss,storage,candidates])
    return rows


def preflight():
    coverage = json.loads(subprocess.check_output([BIN,"coverage"]))
    from a11_review import verify_coverage
    verify_coverage(coverage)
    jobs = [r[:3] for r in schedule(0)]
    lines = subprocess.check_output([ALLOC],input=b"".join(encode(j)+b"\n" for j in jobs))
    allocations = [[*j,*json.loads(line)] for j,line in zip(jobs,lines.splitlines(),strict=True)]
    return coverage,allocations


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["run","replay"])
    p.add_argument("number",type=int)
    args=p.parse_args()
    directory=BASE/"a11"/str(args.number)
    output=directory/"records.json"
    from a11_review import reduce_blocks, report
    if args.action=="replay":
        data=json.loads(output.read_bytes())
        report(reduce_blocks(data))
        return
    meta=dict(os=platform.platform(),host=digest(platform.node().encode()),
              files=signature(["docs/a11-protocol.md","experiments/a11.py","experiments/e1_energy.py"]),
              worker=digest(BIN.read_bytes()),alloc=digest(ALLOC.read_bytes()))
    with exclusive(BASE/"benchmark.lock"):
        coverage,allocations=preflight()
        key=digest(encode([meta,coverage,allocations]))
        blocks=[]
        meter=Package()
        try:
            with subprocess.Popen([BIN],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as worker:
                for b in range(12):
                    path=directory/f"{b}.bin"
                    if not path.exists():
                        save(path,key+str(b),collect(worker,meter,b))
                    rows=read(path,key+str(b))
                    if [tuple(r[:4]) for r in rows]!=schedule(b):
                        raise ValueError("order")
                    blocks.append(rows)
                worker.stdin.close()
                if worker.wait(timeout=10):
                    raise RuntimeError("worker")
        finally:
            meter.close()
        data=dict(meta=meta,coverage=coverage,allocations=allocations,blocks=blocks)
        reduce_blocks(data)
        blob=encode(data)
        atomic(output,blob)
        print(directory,digest(blob))


if __name__=="__main__":
    main()
