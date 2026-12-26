"""Opt-in E2 Windows worker controller. Use an integer run number to resume."""
import json
import platform
import random
import subprocess
import sys
from time import perf_counter_ns

import psutil
from e1_energy import Package
from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature

ARMS = "off repeat full fixed batch static cache analytical1 analytical5 adaptive1 adaptive5".split()
BIN = ROOT / "target/release/e2.exe"


def order(b):
    names = ARMS.copy()
    random.Random(52000+b).shuffle(names)
    return names


def send(worker, payload):
    worker.stdin.write(payload + b"\n")
    worker.stdin.flush()
    response = worker.stdout.readline().strip()
    if not response:
        raise RuntimeError("E2 worker exited")
    return response


def run(worker, meter, block):
    proc = psutil.Process(worker.pid)
    results = {}
    for name in order(block):
        seed = 52000 + 97*block
        if send(worker, encode([name, seed])) != b"ready":
            raise RuntimeError("warm-up failed")
        start = perf_counter_ns()
        lo = meter.read()
        if send(worker, b"go") != b"done":
            raise RuntimeError("execution failed")
        hi = meter.read()
        elapsed = perf_counter_ns()-start
        if hi <= lo:
            raise ValueError("package counter failed")
        rss = proc.memory_info().rss
        record = json.loads(send(worker, b"report"))
        if (len(record["rows"]) != 132 or len(record["times"]) != 16
                or not 0 < record["wall"] <= elapsed):
            raise ValueError(name)
        results[name] = dict(record, lo=lo, hi=hi, elapsed=elapsed, rss=rss)
    return results


def main(number):
    directory = BASE / "e2" / str(number)
    meta = dict(host=digest(platform.node().encode()), os=platform.platform(),
                worker=digest(BIN.read_bytes()), sources=signature([
                    "experiments/e2.py", "experiments/e1_energy.py",
                    "docs/e2-protocol.md", "src/bin/e2/main.rs", "src/bin/e2/profile.rs"]))
    key = digest(encode(meta))
    meter = Package()
    blocks = []
    try:
        with exclusive(BASE / "benchmark.lock"), subprocess.Popen(
                [BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:
            for b in range(16):
                path = directory / f"{b}.bin"
                if not path.exists():
                    save(path, key+str(b), run(worker, meter, b))
                block = read(path, key+str(b))
                if list(block) != order(b):
                    raise ValueError("order mismatch")
                blocks.append(block)
            worker.stdin.close()
            if worker.wait(timeout=10):
                raise RuntimeError("worker failed")
            blob = encode(dict(meta=meta, blocks=blocks))
            atomic(directory / "records.json", blob)
            print(directory, digest(blob))
    finally:
        meter.close()


if __name__ == "__main__":
    main(int(sys.argv[1]))
