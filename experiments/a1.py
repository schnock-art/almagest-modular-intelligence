"""Windows A1 release matrix. Reuse E1 package meter and rehearsal storage."""
import itertools
import json
import platform
import random
import subprocess
import sys
import time

import psutil
from e1_energy import Package
from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature

BIN = ROOT / "target/release/a1-bench.exe"
COUNT = 3_000_000


def schedule(block):
    cells = list(itertools.product([0,4,16], ["plan","direct","reuse","direct_fresh","fresh"]))
    random.Random(61000+block).shuffle(cells)
    return cells


def collect(block, worker, meter):
    rows = []
    proc = psutil.Process(worker.pid)
    for depth, mode in schedule(block):
        worker.stdin.write(encode([mode, depth, COUNT])+b"\n")
        worker.stdin.flush()
        if worker.stdout.readline().strip()!=b"ready":
            raise RuntimeError("A1 setup or trace check failed")
        t = time.perf_counter_ns()
        lo = meter.read()
        worker.stdin.write(b"go\n")
        worker.stdin.flush()
        wall, *sizes = json.loads(worker.stdout.readline())
        hi = meter.read()
        elapsed = time.perf_counter_ns()-t
        if not (0 < lo < hi and 0 < wall <= elapsed):
            raise ValueError((depth, mode, lo, hi, wall, elapsed))
        rows.append([depth, mode, COUNT, wall, lo, hi, elapsed, proc.memory_info().rss, sizes])
    return rows


def main(run):
    directory = BASE / "a1" / str(run)
    meta = dict(host=digest(platform.node().encode()), os=platform.platform(),
                binary=digest(BIN.read_bytes()), files=signature([
                    "experiments/a1.py","experiments/e1_energy.py","src/a1/mod.rs",
                    "src/a1/graph.rs","src/bin/a1-bench.rs","docs/a1-protocol.md"]))
    key = digest(encode(meta))
    meter = Package()
    try:
        with exclusive(BASE / "benchmark.lock"), subprocess.Popen(
                [BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:
            blocks = []
            for b in range(12):
                path = directory / f"{b}.bin"
                if not path.exists():
                    save(path, key+str(b), collect(b,worker,meter))
                rows = read(path,key+str(b))
                if [(r[0],r[1]) for r in rows]!=schedule(b):
                    raise ValueError("order mismatch")
                blocks.append(rows)
            worker.stdin.close()
            if worker.wait(timeout=10):
                raise RuntimeError("worker failed")
            blob = encode(dict(meta=meta,blocks=blocks))
            atomic(directory/"records.json",blob)
            print(directory,digest(blob))
    finally:
        meter.close()


if __name__=="__main__":
    main(int(sys.argv[1]))
