"""M3.2 synthetic-only adapter for the M3.1.4 serial controller."""
import argparse
import itertools
import json
import os
import platform
import subprocess
import time

from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature

HOME = BASE / "m32"
BINARY = ROOT / "target" / "release" / ("m32-bench.exe" if os.name == "nt" else "m32-bench")
CELLS = list(itertools.product(("mixed", "simple"), (8, 32), (1, 4)))


def fingerprint():
    return dict(binary=digest(BINARY.read_bytes()), system=platform.platform(),
                cpu=platform.processor(), python=platform.python_version(),
                files=signature(["docs/m3.2-protocol.md", "src/m32.rs", "src/lib.rs",
                                 "src/main.rs", "src/bin/m32-bench.rs", "Cargo.lock",
                                 "experiments/m32.py", "experiments/m314_store.py"]))


def measure(*args):
    return json.loads(subprocess.check_output([BINARY, *map(str, args)], cwd=ROOT))


def control(action):
    with exclusive(BASE / "benchmark.lock"):
        latest = HOME / "latest"
        if action == "run":
            run = str(time.time_ns())
            metadata = fingerprint()
            atomic(HOME / run / "environment.json", encode(metadata))
            atomic(latest, run.encode())
        else:
            run = latest.read_text()
            if not run.isdecimal():
                raise ValueError("invalid run id")
            metadata = json.loads((HOME / run / "environment.json").read_bytes())
            if action == "resume" and metadata != fingerprint():
                raise ValueError("M3.2 fingerprint changed, start a new run")
        directory = HOME / run
        execute = action in ("run", "resume")
        if execute and measure("sweep") is not True:
            raise ValueError("failed analytical sweep")
        cells = []
        for kind, n, depth in CELLS:
            path = directory / f"{kind}-{n}-{depth}.z"
            key = digest(encode([run, metadata, kind, n, depth]))
            if not path.exists():
                if not execute:
                    continue
                row = measure(n, depth, kind)
                if (row["simple"], row["n"], row["depth"]) != (kind == "simple", n, depth):
                    raise ValueError("unexpected workload")
                save(path, key, row)
            cells.append(read(path, key))
        result = dict(run=run, completed=len(cells), total=len(CELLS),
                      useful=sum(c["useful"] for c in cells))
        if len(cells) == len(CELLS):
            if action != "status":
                atomic(directory / "report.json", encode(dict(environment=metadata, cells=cells)))
            result["directory"] = str(directory)
        elif action == "report":
            raise ValueError("incomplete run, resume first")
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "resume", "status", "report"])
    parser.add_argument("stage", choices=["m3.2"])
    print(encode(control(parser.parse_args().action)).decode())
