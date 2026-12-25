"""Serial CPU studies with isolated, immutable per-seed records."""
import argparse
import json
import os
import platform
import subprocess
import time

from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature
from repair_audit import audit, patches

STAGES = ["m3.3.5"] + [f"m3.4.{i}" for i in range(7)] + ["m3.4", "m3.4.6-grouped", "m3.4.6-stress"]
EXE = ROOT / "target/release" / ("repair.exe" if os.name == "nt" else "repair")
CONSOLIDATION = [f"m3.5.{i}" for i in range(9)] + ["m3.5", "m3.5.5-transfer"]


DEVELOPMENT = [f"m3.6.{i}" for i in range(9)] + ["m3.6", "m3.6-continuity", "m3.6-controls"]


KNOWLEDGE = [f"m3.7.{i}" for i in range(10)] + ["m3.7", "m3.7-continuity", "m3.7-origin"]


def executable(stage):
    if stage in KNOWLEDGE:
        return EXE.with_name("knowledge" + EXE.suffix)
    if stage in DEVELOPMENT:
        return EXE.with_name("develop" + EXE.suffix)
    return EXE.with_name("consolidate" + EXE.suffix) if stage in CONSOLIDATION else EXE


def fingerprint(stage):
    files = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.rs"))
    if stage in KNOWLEDGE:
        files += ["experiments/knowledge.py", "docs/m3.7.0-protocol.md", "docs/m3.7-methods.md"]
    if stage in DEVELOPMENT:
        files += ["experiments/development.py", "docs/m3.6.0-protocol.md", "docs/m3.6-methods.md"]
    if stage in CONSOLIDATION:
        files += ["experiments/consolidation.py", "docs/m3.5.0-protocol.md"]
        if stage == "m3.5.8":
            files.append("docs/m3.5.8-sensitivity-protocol.md")
    return dict(binary=digest(executable(stage).read_bytes()), cpu=platform.processor(),
                system=platform.platform(), python=platform.python_version(),
                files=signature(files+["Cargo.toml", "Cargo.lock", "experiments/m314_store.py",
                    "experiments/repair.py", "experiments/repair_audit.py",
                    f"docs/{stage}-protocol.md"]))


def control(stage, action):
    home = BASE / stage
    latest = home / "latest"
    if stage in KNOWLEDGE:
        start = 39001 + 100*KNOWLEDGE.index(stage)
    elif stage in DEVELOPMENT:
        start = 37001 + 100*DEVELOPMENT.index(stage)
    elif stage in CONSOLIDATION:
        start = 36101 if stage == "m3.5.5-transfer" else 35001 + 100*CONSOLIDATION.index(stage)
    else:
        start = 33601 if stage == STAGES[0] else 33901+100*STAGES.index(stage)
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
        data = []
        for seed in range(start, start+5):
            key = digest(encode([stage, run, meta, seed]))
            path = directory / f"{seed}.z"
            if not path.exists():
                if action not in ("run", "resume"):
                    continue
                row = json.loads(subprocess.check_output([executable(stage), stage, str(seed)], cwd=ROOT))
                save(path, key, row)
            item = read(path, key)
            if item["seed"] != seed:
                raise ValueError("wrong seed in checkpoint")
            data.append(item)
        result = dict(directory=str(directory), completed=len(data), total=5)
        if action != "status":
            if len(data) != 5:
                raise ValueError("incomplete study")
            if stage in KNOWLEDGE:
                from knowledge import evaluate
                passed, failed, metrics = evaluate(stage, data)
            elif stage in DEVELOPMENT:
                from development import evaluate
                passed, failed, metrics = evaluate(stage, data)
            elif stage in CONSOLIDATION:
                from consolidation import evaluate
                passed, failed, metrics = evaluate(stage, data)
            else:
                passed, failed, metrics = audit(stage, data)
            result["verdict"] = "reject" if failed else "accept" if passed else "inconclusive"
            revisions = list(patches(stage, data, digest(encode(meta))))
            if revisions:
                atomic(directory / "edits.json", encode(revisions))
            atomic(directory / "report.json", encode(dict(result, first_seed=start, data=data,
                                                           metrics=metrics)))
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["run", "status", "resume", "report"])
    parser.add_argument("stage", choices=STAGES + CONSOLIDATION + DEVELOPMENT + KNOWLEDGE)
    args = parser.parse_args()
    print(encode(control(args.stage, args.action)).decode())
