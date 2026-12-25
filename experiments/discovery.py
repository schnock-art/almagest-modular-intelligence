"""M3.3 bounded synthetic studies on the M3.1.4 checkpoint substrate."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import json
import os
import platform
from statistics import mean, median
import subprocess
import time

from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature

STAGES = [f"m3.3.{i}" for i in range(5)] + ["m3.3"]
EXE = ROOT / "target/release" / ("discovery.exe" if os.name == "nt" else "discovery")


def analyze(item):
    stage, path, key = item
    data = read(path, key)
    rows = data["rows"]
    if stage == "m3.3.0":
        gains = [mean(row["pooled"]["net"]-row[m]["net"] for row in rows.values())
                 for m in ("shared", "fixed")]
        violations = sum(r["violations"] for row in rows.values() for r in row.values())
        result = dict(gains=gains, violations=violations)
    else:
        from discovery_gates import analyze_seed
        result = analyze_seed(stage, rows)
    result["median_ns"] = median(data["ns"])
    return result, data


def verdict(stage, results):
    if stage == "m3.3.0":
        means = list(map(mean, zip(*(r["gains"] for r in results))))
        if min(means) <= 0 or any(r["violations"] for r in results):
            return "reject"
        return "accept" if min(means) >= .25 and all(min(r["gains"]) > 0 for r in results) else "inconclusive"
    from discovery_gates import decide
    return decide(stage, results)


def fingerprint(stage):
    files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.rs"))
    return dict(binary=digest(EXE.read_bytes()), cpu=platform.processor(),
                system=platform.platform(), python=platform.python_version(),
                files=signature(files+["Cargo.toml", "Cargo.lock", "experiments/m314_store.py",
                    "experiments/discovery.py", f"docs/{stage}-protocol.md"]+
                    (["experiments/discovery_gates.py"] if stage != "m3.3.0" else [])))


def control(stage, action):
    home = BASE / stage
    latest = home / "latest"
    start = 33001+100*STAGES.index(stage)
    with exclusive(BASE / "benchmark.lock"):
        if action == "run":
            run = str(time.time_ns())
            meta = fingerprint(stage)
            atomic(home / run / "environment.json", encode(meta))
            atomic(latest, run.encode())
        else:
            run = latest.read_text()
            if not run.isdecimal():
                raise ValueError("invalid identifier")
            meta = json.loads((home / run / "environment.json").read_bytes())
            if action == "resume" and meta != fingerprint(stage):
                raise ValueError("fingerprint changed")
        directory = home / run
        jobs = []
        for seed in range(start, start+5):
            key = digest(encode([stage, run, meta, seed]))
            path = directory / f"{seed}.z"
            if not path.exists():
                if action not in ("run", "resume"):
                    continue
                row = json.loads(subprocess.check_output([EXE, stage, str(seed)], cwd=ROOT))
                save(path, key, row)
            read(path, key, verify_only=True)
            jobs.append((stage, path, key))
        result = dict(directory=str(directory), completed=len(jobs), total=5)
        if action != "status":
            if len(jobs) != 5:
                raise ValueError("incomplete study")
            with ProcessPoolExecutor(max_workers=3) as pool:
                summaries, data = zip(*pool.map(analyze, jobs))
            result["verdict"] = verdict(stage, summaries)
            atomic(directory / "report.json", encode(dict(result, first_seed=start,
                   summaries=summaries, data=data)))
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "status", "resume", "report"])
    parser.add_argument("stage", choices=STAGES)
    args = parser.parse_args()
    print(encode(control(args.stage, args.action)).decode())
