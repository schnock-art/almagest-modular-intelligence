"""Additional gross package study. Windows PDH with English counter paths."""
import ctypes as ct
import csv
import json
import math
import random
import subprocess
import sys
import time
from statistics import median

from e1 import BASE, ROOT, WORKER, TASKS, Engine, cv, encode, exclusive, vision
from m314_store import read, save, signature, digest, atomic


class Raw(ct.Structure):
    _fields_ = [("status", ct.c_uint32), ("stamp", ct.c_uint32 * 2),
                ("value", ct.c_int64), ("second", ct.c_int64), ("multi", ct.c_uint32)]


def check(code):
    if code:
        raise OSError(hex(code & 0xffffffff))


class Package:
    def __init__(self):
        self.api = ct.WinDLL("pdh")
        self.query = ct.c_void_p()
        self.channel = ct.c_void_p()
        check(self.api.PdhOpenQueryW(None, 0, ct.byref(self.query)))
        check(self.api.PdhAddEnglishCounterW(
            self.query, r"\Energy Meter(RAPL_Package0_PKG)\Energy", 0,
            ct.byref(self.channel)))

    def read(self):
        check(self.api.PdhCollectQueryData(self.query))
        raw = Raw()
        check(self.api.PdhGetRawCounterValue(self.channel, None, ct.byref(raw)))
        if raw.status not in (0, 1) or raw.value <= 0:
            raise ValueError(raw.status)
        return raw.value

    def close(self):
        check(self.api.PdhCloseQuery(self.query))


def schedule(b):
    with (ROOT / "docs/e1-measurements.csv").open() as f:
        times = {(r["task"], r["arm"]): float(r["ns"]) for r in csv.DictReader(f)}
    rng = random.Random(81100+b)
    names = list(TASKS)
    rng.shuffle(names)
    for name in names:
        arms = list("DMRSF")
        rng.shuffle(arms)
        for arm in arms:
            unit = 256 if name == "scalar" else 16
            yield name, arm, b, unit * math.ceil(4e8 / times[name, arm] / unit)


def collect(b, worker, ocr, meter):
    rows = []
    for name, arm, phase, n in [("idle", "-", b, 0), *schedule(b)]:
        if name == "ocr":
            ocr(arm, phase, 1)
        t = time.perf_counter_ns()
        before = meter.read()
        if name == "idle":
            time.sleep(0.4)
            batch, events = 0, 0
        elif name == "ocr":
            batch, _, events, _ = ocr(arm, phase, n)
        else:
            worker.stdin.write(encode([name, arm, phase, n]) + b"\n")
            worker.stdin.flush()
            batch, _, events, _ = json.loads(worker.stdout.readline())
        after = meter.read()
        elapsed = time.perf_counter_ns() - t
        if (after <= before or events != dict(S=n//16, F=n).get(arm, 0)
                or (n and not 0 < batch <= elapsed)):
            raise ValueError((name, arm, before, after, batch, elapsed))
        rows.append([name, arm, phase, n, before, after, elapsed, batch, events])
    return rows


def report(rows):
    print("sleep W", median((r[5]-r[4])*3.6/r[6] for r in rows if not r[3]))
    for name in TASKS:
        cost = {a: [(r[5]-r[4])*3.6e-9/r[3] for r in rows if r[:2] == [name, a]]
                for a in "DMRSF"}
        print(name)
        for a, values in cost.items():
            delta = [100*(x/y-1) for x, y in zip(values, cost["M"], strict=True)]
            print(a, *(f"{x:.4g}" for x in (median(values), median(delta),
                                            min(delta), max(delta))))


def main(number):
    directory = BASE / "e1-energy" / str(number)
    key = digest(encode(signature(["experiments/e1.py", "experiments/e1_energy.py",
                                   "docs/e1-measurements.csv", "perception/engine.py",
                                   "target/release/e1.exe"])))
    cv.setNumThreads(1)
    meter = Package()
    rows = []
    try:
        with exclusive(BASE / "benchmark.lock"), Engine() as engine, subprocess.Popen(
                [WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:
            ocr = vision(engine)
            t = time.perf_counter_ns()
            for _ in range(100):
                meter.read()
            print("ns/read", (time.perf_counter_ns()-t)/100, flush=True)
            for b in range(8):
                path = directory / f"{b}.bin"
                if not path.exists():
                    save(path, key+str(b), collect(b, worker, ocr, meter))
                rows.extend(read(path, key+str(b)))
            worker.stdin.close()
            if worker.wait(timeout=10):
                raise RuntimeError("worker failed")
    finally:
        meter.close()
    atomic(directory / "records.json", encode(rows))
    report(rows)


if __name__ == "__main__":
    main(int(sys.argv[1]))
