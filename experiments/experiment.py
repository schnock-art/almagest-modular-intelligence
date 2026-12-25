"""Local, test-only AMI experiment controller. No background model or network dependency."""
import argparse
from collections import defaultdict
import concurrent.futures as futures
import json
import multiprocessing
import os
from pathlib import Path
import sys
import time
import traceback

for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[variable] = "1"

from m314_store import BASE, ROOT, atomic, digest, encode, exclusive, read, save, signature
from m314_report import archived, summarize

VERSION = "m3.1.4"
LOCK = BASE / "benchmark.lock"
DEFAULT_WORKERS = min(6, max(1, (os.cpu_count() or 2) // 2))


def load(path):
    return json.loads(path.read_bytes())


def key(*parts):
    return digest(encode(parts))


def plan(artifacts, condition):
    by_condition = defaultdict(list)
    for item in artifacts:
        by_condition[item["condition"]].append(item)
    if len(by_condition) != 16 or any(len(v) != 40 for v in by_condition.values()):
        raise ValueError("unexpected M3.1 manifest")
    if condition and condition not in by_condition:
        raise ValueError("unknown condition, use an exact M3.1 condition name")
    return {c: by_condition[c] for c in sorted(by_condition) if not condition or c == condition}


class Progress:
    def __init__(self, directory, workers):
        self.directory = directory
        self.start = time.monotonic()
        self.state = dict(test_only=True, version=VERSION, status="running", pid=os.getpid(),
                          workers=workers, stage="preflight", stage_seconds={}, cache_hits=0,
                          cache_misses=0, reused={}, started=time.time())
        self.update()

    def update(self, **changes):
        self.state.update(changes, elapsed_seconds=round(time.monotonic()-self.start, 3),
                          updated=time.time())
        atomic(self.directory / "status.json", encode(self.state))

    def log(self, **fields):
        with (self.directory / "events.jsonl").open("ab") as f:
            f.write(encode(dict(time=time.time(), **fields)) + b"\n")

    def begin(self, stage, total):
        self.stage_start = time.monotonic()
        self.state["reused"][stage] = 0
        self.update(stage=stage, completed=0, total=total, stage_eta_seconds=None)

    def advance(self, name, reused=False, **profile):
        s = self.state
        stage = s["stage"]
        s["reused"][stage] += int(reused)
        s["cache_hits"] += profile.get("hits", 0)
        s["cache_misses"] += profile.get("misses", 0)
        done = s["completed"] + 1
        new = done - s["reused"][stage]
        duration = time.monotonic()-self.stage_start
        eta = round(duration * (s["total"]-done)/new, 1) if new else None
        s["stage_seconds"][stage] = round(duration, 3)
        self.log(stage=stage, checkpoint=name, reused=reused, **profile)
        self.update(completed=done, stage_eta_seconds=eta)


def stage_files():
    return signature(["experiments/m314_analysis.py", "experiments/m312_evaluate.py",
                      "experiments/m313_pipeline.py"])


def run(directory, config, progress):
    import m314_measure as timing
    from m314_analysis import worker

    if timing.np.__version__ != "2.3.5":
        raise ValueError("set AMI_PYTHON to Python 3.12 with NumPy 2.3.5")
    manifest, _ = timing.archive.verify_archive()
    groups = plan(manifest["artifacts"], config["condition"])
    reference = Path(config["reference"]) if config["reference"] else None
    if reference:
        archived(reference, "summary.json")
    frozen = timing.fingerprints()
    analysis = stage_files()
    controller = signature(["experiments/experiment.py", "experiments/m314_store.py",
                            "experiments/m314_report.py"])
    provenance = dict(measurement=frozen, analysis=analysis, controller=controller,
                      manifest=key(manifest), replicates=timing.REPS)
    atomic(directory / "provenance.json", encode(provenance))

    def guard():
        if (timing.fingerprints() != frozen or stage_files() != analysis
                or signature(controller) != controller):
            raise RuntimeError("source or benchmark changed during run")

    # Derive a new namespace for a changed dependency. Preserve older checkpoints.
    bench_id = key(frozen, key(manifest), "measurement.v1")
    analysis_id = key(bench_id, analysis, timing.REPS, "analysis.v1")
    cache = directory / "checkpoints"
    measured, reports, gates = {}, defaultdict(list), defaultdict(list)
    progress.update(conditions=list(groups), measurement_id=bench_id, analysis_id=analysis_id)
    progress.begin("measurement", 40 * len(groups))
    timing.design()
    for condition, items in groups.items():
        for index, item in enumerate(items):
            name = f"{condition}-{index:02}"
            path = cache / bench_id / (name + ".z")
            src = (path, key(bench_id, item))
            if path.exists():
                checksum = read(*src, verify_only=True)
                progress.advance(name, reused=True)
            else:
                guard()
                value = timing.measure(item)
                guard()
                checksum = save(*src, value)
                progress.advance(name, seconds=value["measurement_seconds"],
                                 loading=value["verified_loading_seconds"])
            measured[item["artifact"]] = (src, checksum)
    guard()

    def submit(pool, stage, jobs):
        progress.begin(stage, len(jobs))
        pending = {}
        checksums = {}
        for inputs, output in jobs:
            path = output[0]
            if path.exists():
                checksums[path] = read(*output, verify_only=True)
                progress.advance(path.stem, reused=True)
            else:
                pending[pool.submit(worker, (stage, inputs, output))] = path
        try:
            for task in futures.as_completed(pending):
                path = pending[task]
                checksum, profile = task.result()
                checksums[path] = checksum
                progress.advance(path.stem, **profile)
        except BaseException:
            for task in pending:
                task.cancel()
            raise
        guard()
        return checksums

    # No analytical worker exists during a timed batch.
    with futures.ProcessPoolExecutor(max_workers=progress.state["workers"],
                                     mp_context=multiprocessing.get_context("spawn")) as pool:
        jobs = []
        for condition, items in groups.items():
            for item in items:
                src, checksum = measured[item["artifact"]]
                output = (cache / analysis_id / src[0].name, key(analysis_id, checksum))
                reports[condition].append(output)
                jobs.append(([src], output))
        checksums = submit(pool, "analysis", jobs)

        jobs = []
        for condition, items in groups.items():
            for family in ("linear", "relu64x2"):
                for objective in ("direction", "cartesian"):
                    sources = [r for item, r in zip(items, reports[condition], strict=True)
                               if item["family"] == family and item["objective"] == objective]
                    path = cache / analysis_id / f"gate-{condition}-{family}-{objective}.z"
                    output = (path, key("comparison.v1", [checksums[p] for p,_ in sources]))
                    gates[condition].append(output)
                    jobs.append((sources, output))
        submit(pool, "comparison", jobs)

    progress.begin("report", 1)
    summary = summarize(reports, gates, reference)
    guard()
    progress.advance("summary")
    summary.update(version=VERSION, test_only=True, conditions=list(groups), groups_per_condition=544,
                   bootstrap_replicates=timing.REPS, measurement_id=bench_id, analysis_id=analysis_id,
                   checkpoint_bytes=sum(p.stat().st_size for id_ in (bench_id, analysis_id)
                                        for p in (cache / id_).glob("*.z")),
                   stage_seconds=progress.state["stage_seconds"],
                   elapsed_seconds=progress.state["elapsed_seconds"], workers=progress.state["workers"],
                   reused=progress.state["reused"], cache_hits=progress.state["cache_hits"],
                   cache_misses=progress.state["cache_misses"])
    payload = encode(summary)
    atomic(directory / "report.json", payload)
    progress.log(stage="complete", report_sha256=digest(payload), summary=summary)
    progress.update(status="complete", report_sha256=digest(payload))
    return summary


def status(directory):
    path = directory / "status.json"
    if not path.exists():
        return {"status": "not_started"}
    info = load(path)
    if info["status"] == "running":
        try:
            with exclusive(LOCK):
                info = load(path)
                if info["status"] == "running":
                    info["status"] = "interrupted"
        except RuntimeError:
            info["seconds_since_update"] = round(time.time()-info["updated"], 1)
    return info


def main():
    parser = argparse.ArgumentParser(prog="ami experiment")
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("run", "resume", "status", "report"):
        p = actions.add_parser(action)
        p.add_argument("version", nargs="?", default=VERSION,
                       choices=[VERSION, "m3.1.3"] if action == "report" else [VERSION])
        p.add_argument("--id", default="default", help="local run name")
        if action in ("run", "resume"):
            p.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
        if action == "run":
            p.add_argument("--condition", help="restrict to one complete condition")
        if action in ("run", "report"):
            p.add_argument("--reference", type=Path, help="sealed M3.1.3 archive directory")
    args = parser.parse_args()
    if len(args.id) > 32 or not args.id.isascii() or not args.id.replace("-", "").replace("_", "").isalnum():
        parser.error("use a short alphanumeric run id with optional - or _")
    directory = BASE / VERSION / ("run-" + args.id)
    if args.action == "status":
        return status(directory)
    if args.action == "report":
        if args.version == "m3.1.3":
            reference = args.reference or ROOT / "archives/m313-test-rehearsal-v1"
            data = archived(reference, "summary.json")
            return {k: v for k,v in data.items() if k != "conditions"}
        if args.reference:
            parser.error("use --reference with run or report m3.1.3")
        state = status(directory)
        if state["status"] != "complete":
            raise ValueError(f"no complete report, status is {state['status']}")
        payload = (directory / "report.json").read_bytes()
        if digest(payload) != state["report_sha256"]:
            raise ValueError("report checksum mismatch")
        return json.loads(payload)
    if not 1 <= args.workers <= 32:
        parser.error("workers must be between 1 and 32")
    with exclusive(LOCK):
        config_path = directory / "config.json"
        if args.action == "run":
            if config_path.exists():
                raise ValueError("run already exists, use resume or a new --id")
            if args.condition is not None:
                if not args.condition:
                    parser.error("empty condition")
                plan(load(ROOT / "docs/m3.1-selection.json")["artifacts"], args.condition)
            if args.reference:
                archived(args.reference, "summary.json")
            config = dict(version=VERSION, condition=args.condition,
                          reference=str(args.reference.resolve()) if args.reference else None)
            atomic(config_path, encode(config))
        else:
            if not config_path.exists():
                raise ValueError("no run to resume")
            config = load(config_path)
            if config.get("version") != VERSION:
                raise ValueError("incompatible configuration")
        progress = Progress(directory, args.workers)
        print(f"Test rehearsal started. Local progress in {directory}", file=sys.stderr, flush=True)
        try:
            return run(directory, config, progress)
        except BaseException as exc:
            progress.log(error=traceback.format_exc())
            progress.update(status="interrupted" if isinstance(exc, KeyboardInterrupt) else "failed",
                            error=str(exc)[:500])
            raise


if __name__ == "__main__":
    try:
        print(encode(main()).decode())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as error:
        print(encode(dict(error=str(error))).decode(), file=sys.stderr)
        sys.exit(1)
