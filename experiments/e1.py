"""Windows E1 release controller. Run from root in target/m4-env."""
import argparse
import json
import platform
import random
import subprocess
import sys
from time import perf_counter_ns as wall, process_time_ns as cpu

from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature

sys.path.insert(0, str(ROOT / "perception"))
from engine import Engine, tess
from sources import cv, frame, panel
import psutil

TASKS = {"scalar": 200000, "16": 65536, "1024": 1024, "65536": 32,
         "pipeline": 8192, "ocr": 16}
PROBES = "noop clock counter boundary trace alloc copy validate quota json".split()
WORKER = ROOT / "target/release/e1.exe"


def schedule(block):
    rng = random.Random(41001 + block)
    jobs = list(TASKS) + PROBES
    rng.shuffle(jobs)
    for name in jobs:
        arms = list("DMRSF") if name in TASKS else ["D"]
        rng.shuffle(arms)
        for arm in arms:
            yield name, arm, block % 16, TASKS.get(name, 65536)


def vision(engine):
    image = frame(panel())
    reference, _ = engine.extract(image)
    expected = [dict(text=text, confidence=reference[i]["confidence"],
                     source=image.meta["id"], region=[0, i * 200, 800, 200])
                for i, text in enumerate(["A 16.2 C", "B 35.6 C"])]

    def task():
        tokens, stats = engine.extract(image, timed=False)
        if tokens != expected or stats["copy_bytes"] != 320000:
            raise ValueError(tokens)

    queue = [task]

    def batch(arm, phase, count):
        events = size = 0
        buf = bytearray()
        c, t = cpu(), wall()
        if arm == "D":
            for _ in range(count):
                task()
        elif arm in ("M", "R"):
            for _ in range(count):
                queue[0]()
        else:
            for i in range(count):
                if arm == "S" and (i + phase) % 16:
                    queue[0]()
                    continue
                start, before = wall(), cpu()
                queue[0]()
                used, duration = cpu() - before, wall() - start
                buf[:] = encode((i, duration, used))
                size += len(buf)
                events += 1
        return [wall() - t, cpu() - c, events, size]

    return batch


def validate(rows, block):
    if [tuple(r[:4]) for r in rows] != list(schedule(block)):
        raise ValueError("incomplete schedule")
    for name, arm, _, n, elapsed, used, events, size, rss in rows:
        quota = {"F": n, "S": n // 16}.get(arm, 0)
        if (elapsed <= 0 or events != quota or bool(size) != bool(events)
                or rss <= 0 or (name in TASKS and (used is None or used < 0))):
            raise ValueError(name)


def collect(worker, engine, directory, key):
    ocr = vision(engine)
    processes = [psutil.Process(worker.pid), psutil.Process()]
    for block in range(24):
        path = directory / f"{block}.bin"
        identity = f"{key}-{block}"
        if path.exists():
            rows = read(path, identity)
        else:
            rows = []
            for job in schedule(block):
                name, arm, phase, n = job
                if name == "ocr":
                    ocr(arm, phase, 1)
                    result = ocr(arm, phase, n)
                else:
                    worker.stdin.write(encode(job) + b"\n")
                    worker.stdin.flush()
                    result = json.loads(worker.stdout.readline())
                rss = processes[name == "ocr"].memory_info().rss
                rows.append([*job, *result, rss])
            validate(rows, block)
            save(path, identity, rows)
        validate(rows, block)
        yield rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=int, help="same number resumes a matching run")
    args = parser.parse_args()
    cv.setNumThreads(1)
    directory = BASE / "e1" / str(args.run)
    meta = dict(os=platform.platform(), python=platform.python_version(),
                cpu=platform.processor(), host=digest(platform.node().encode()),
                tesseract=tess.tesseract_version().splitlines()[0], cv=cv.__version__,
                worker=digest(WORKER.read_bytes()), joules=None,
                sources=signature(["src/bin/e1.rs", "experiments/e1.py",
                                   "perception/engine.py", "perception/sources.py",
                                   "docs/e1-protocol.md"]))
    key = digest(encode(meta))
    with exclusive(BASE / "benchmark.lock"), Engine() as engine, subprocess.Popen(
            [WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:
        blocks = list(collect(worker, engine, directory, key))
        worker.stdin.close()
        if worker.wait(timeout=10):
            raise RuntimeError("worker failed")
    output = directory / "records.json"
    atomic(output, encode(dict(meta=meta, blocks=blocks)))
    print(output, digest(output.read_bytes()))


if __name__ == "__main__":
    main()
