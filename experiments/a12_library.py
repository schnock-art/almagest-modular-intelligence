"""Exploratory cost reference using the unchanged A1.1 release harness."""

import json, random, subprocess, statistics
from a12 import BIN


def compare():
    times = {}
    with subprocess.Popen(
        [BIN / "a11-bench.exe"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as w:
        for i in range(9):
            cells = [
                (width, stage)
                for width in [3, 1024]
                for stage in ("kernel", "hand", "fresh", "reuse")
            ]
            random.Random(954000 + i).shuffle(cells)
            for width, stage in cells:
                n = 20000
                print(json.dumps([98, width, stage, n]), file=w.stdin, flush=True)
                if w.stdout.readline().strip() != "ready":
                    raise RuntimeError("worker failed")
                print("go", file=w.stdin, flush=True)
                elapsed = json.loads(w.stdout.readline())[0]
                times.setdefault(f"{width}-{stage}", []).append(elapsed / n)
        w.stdin.close()
        if w.wait() != 0:
            raise RuntimeError("worker failed")
    return {k: statistics.median(v) for k, v in sorted(times.items())}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
