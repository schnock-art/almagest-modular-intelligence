"""Serial synthetic studies. No imports from training or reserved generators."""
import argparse
import json
import os
import platform
import subprocess
import time
from itertools import product
from statistics import mean, median

from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature

EXE = ROOT / "target/release" / ("study.exe" if os.name == "nt" else "study")
STREAMS = ("stationary", "transfer", "gradual", "abrupt", "arrival", "fixed")
MODES = ("full", "selected", "sparse")


def cells(stage):
    if stage == "m3.2.1":
        return [(32102, "stationary", "full"), *product(range(32111, 32114), STREAMS, MODES)]
    from reuse_report import design
    return design()


def fingerprint(stage):
    sources = [str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.rs")]
    return dict(binary=digest(EXE.read_bytes()), cpu=platform.processor(),
                system=platform.platform(), python=platform.python_version(),
                files=signature(sorted(sources) + ["Cargo.lock", "Cargo.toml",
                    f"docs/{stage}-protocol.md", "experiments/study.py",
                    "experiments/m314_store.py"] +
                    (["experiments/reuse_report.py"] if stage == "m3.2.2" else [])))


def summarize(rows):
    groups = {}
    for stream, mode in product(STREAMS, MODES):
        batch = [r for (seed, s, m), r in rows.items()
                 if seed != 32102 and (s, m) == (stream, mode)]
        def gains(other):
            return [(r["Shared"]["metrics"]["utility"] -
                     r[other]["metrics"]["utility"]) / 1024 for r in batch]
        diffs = {other: gains(other) for other in ("Fixed", "Aware", "Static")}
        passed = all(mean(v) >= .25 and min(v) > 0 for v in diffs.values())
        failed = any(mean(v) <= 0 for v in diffs.values())
        groups[stream + "/" + mode] = dict(gains=diffs, transfer=mean(gains("Bayes")),
            verdict="accept" if passed else "reject" if failed else "inconclusive")
    return groups


def report(directory, rows, stage):
    if stage == "m3.2.1":
        groups = summarize(rows)
        for result in rows.values():
            for r in result.values():
                m = r["metrics"]
                n = m["correct"] + m["wrong"]
                r.update(coverage=n/(n+m["abstain"]), accuracy=m["correct"]/n if n else None,
                         ticks_per_correct=m["ticks"]/m["correct"] if m["correct"] else None,
                         median_ns=list(map(median, zip(*r["ns"]))),
                         **{key: m[key]/m["predictions"] if m["predictions"] else None
                            for key in ("brier", "mae")})
    else:
        from reuse_report import summarize as reuse
        groups = reuse(rows)
    atomic(directory / "report.json", encode(dict(groups=groups, rows=[
        dict(cell=k, result=v) for k, v in rows.items()])))
    return sum(g["verdict"] == "accept" for g in groups.values())


def control(stage, action):
    home = BASE / stage
    latest = home / "latest"
    design = cells(stage)
    with exclusive(BASE / "benchmark.lock"):
        if action == "run":
            run = str(time.time_ns())
            meta = fingerprint(stage)
            atomic(home / run / "environment.json", encode(meta))
            atomic(latest, run.encode())
        else:
            run = latest.read_text()
            if not run.isdecimal():
                raise ValueError("bad run identifier")
            meta = json.loads((home / run / "environment.json").read_bytes())
            if action == "resume" and meta != fingerprint(stage):
                raise ValueError("fingerprint changed")
        directory = home / run
        rows = {}
        for cell in design:
            key = digest(encode([stage, run, meta, cell]))
            path = directory / ("-".join(map(str, cell)) + ".z")
            if not path.exists():
                if action not in ("run", "resume"):
                    continue
                row = json.loads(subprocess.check_output([EXE, stage, *map(str, cell)], cwd=ROOT))
                save(path, key, row)
            rows[cell] = read(path, key)
        result = dict(directory=str(directory), completed=len(rows), total=len(design))
        if action != "status" and len(rows) == len(design):
            result["accepted"] = report(directory, rows, stage)
        elif action == "report":
            raise ValueError("incomplete run")
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "resume", "status", "report"])
    parser.add_argument("stage", choices=["m3.2.1", "m3.2.2"])
    args = parser.parse_args()
    print(encode(control(args.stage, args.action)).decode())
