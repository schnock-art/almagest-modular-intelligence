"""M6/1 local operator. Serial execution, immutable identity, atomic paired cells."""
import argparse
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

from m314_store import ROOT, BASE, atomic, digest, encode, exclusive, read, save
from m6_check import check
from m6_report import summarize

BIN = ROOT/"target/release/m6.exe"
ARMS = "resident all lru lfu threshold cost selective history adaptive".split()
PROGRAMS = "original memo wrapper cse compiled validated aggressive direct".split()
BLOCKS = dict(Smoke=2, Pilot=4, Standard=8, Comprehensive=32)


def cells(profile):
    protected = profile in ("Standard", "Comprehensive")
    for b in range(BLOCKS[profile]):
        # Distinct nonzero reflection parameters and graph seeds across panels.
        seed = (1+list(BLOCKS).index(profile)*40+b)*181
        rng = random.Random(seed)
        group = []

        def pair(k, arms, n=1, cap=4):
            group.append([dict(kind=k, arm=a, n=n, seed=seed, cap=cap)
                          for a in rng.sample(arms, len(arms))])

        for k in "missing unit outside absent denied lossy ambiguous".split():
            pair(k, "fixed fresh simple authored legacy auto".split())
        pair("school", "none repeated volatile diverse balanced transplant remove equalize".split(), 196)
        pair("revision", "full invalidate repair recheck".split())
        lengths = ([1, 10, 100, 1000, 10000] if profile == "Comprehensive"
                   else [100, 1000] if protected else [1000] if profile == "Pilot" else [100])
        for n in lengths:
            for k in ("stable", "cheap", "mixed", "shift"):
                pair(k, ARMS, n)
                if k == "mixed":
                    for cap in (2, 8):
                        pair(k, ARMS, n, cap)
            for k in ("recurring", "rare", "frequent"):
                pair(k, PROGRAMS, n)
        rng.shuffle(group)
        yield from group


def manifest(profile, plans):
    files = [BIN, ROOT/"Cargo.lock", ROOT/"docs/m6-protocol.md",
             ROOT/"scripts/m6.ps1", ROOT/"experiments/m314_store.py", ROOT/"experiments/e1_energy.py",
             *sorted((ROOT/"src/bin/m6").glob("*.rs")),
             *sorted((ROOT/"experiments").glob("m6*.py"))]
    return dict(profile=profile, schema=1, schedule=digest(encode(plans)),
                files={str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in files},
                host=[platform.platform(), platform.processor(), sys.version, os.cpu_count()])


def rpc(proc, q):
    t = time.perf_counter_ns()
    proc.stdin.write(encode(q)+b"\n")
    proc.stdin.flush()
    data = proc.stdout.readline()
    if not data:
        raise RuntimeError("worker terminated")
    r = json.loads(data)
    r["rpc"] = time.perf_counter_ns()-t
    return r


def counter():
    try:
        from e1_energy import Package
        meter = Package()
        return meter, meter.read(), time.perf_counter_ns()
    except Exception:
        return None


def close_counter(state):
    if state:
        meter, before, start = state
        try:
            after = meter.read()
            elapsed = time.perf_counter_ns()-start
            if after > before and elapsed >= 400_000_000:
                return dict(before=before, after=after, ns=elapsed, package_J=(after-before)*3.6e-9)
        except Exception:
            return None
        finally:
            meter.close()
    return None


def launch():
    return subprocess.Popen([BIN], stdin=-1, stdout=-1)


def run_cell(proc, plan):
    rows = []
    for q in plan:
        r = rpc(proc, q)
        if q["kind"] == "stable" and q["n"] in (100, 1000) and q["arm"] in ("resident", "selective"):
            t = time.perf_counter_ns()
            fresh = subprocess.check_output([BIN], input=encode(q)+b"\n", timeout=60)
            r["fresh"] = time.perf_counter_ns()-t
            if json.loads(fresh)["answers"] != r["answers"]:
                raise ValueError("process disagreement")
        rows.append(r)
    return rows


def reduce_cell(plan, rows):
    if len(plan) != len(rows):
        raise ValueError("incomplete pair")
    for q, r in zip(plan, rows):
        stats = check(q, r)
        keep = {k: r[k] for k in ("wall", "rpc", "fresh", "bytes", "hits", "peak",
                                  "rejects", "stages", "fallback", "prefix", "learned", "existing", "prep", "reason") if k in r}
        yield dict(**q, **keep, **stats, evictions=len(r.get("evicted", [])),
                   exam_hits=r.get("hits",0)-r.get("prefix_hits",0),
                   retained=len(r.get("before",[])),
                   compiled=r.get("routes", [])[-100 if q["kind"]=="school" else 0:].count(4))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices="DryRun Run Resume Status Audit Analyze".split())
    parser.add_argument("profile", choices=BLOCKS)
    parser.add_argument("folder", type=Path)
    parser.add_argument("minutes", type=int)
    parser.add_argument("mib", type=int)
    args = parser.parse_args()
    folder = args.folder.resolve()/args.profile
    if ROOT in folder.parents or any((p/".git").exists() for p in folder.parents):
        raise ValueError("choose private storage outside checkouts")
    plans = list(cells(args.profile))
    running = args.mode in ("Run", "Resume")
    path = folder/"manifest.json"
    if args.mode == "Status":
        print(len(list(folder.glob("*.cell"))), "of", len(plans), "cells")
        for p in folder.glob("*.failed"):
            print(p.name, p.read_text()[:250])
        return
    if args.mode == "DryRun" or running:
        current = manifest(args.profile, plans)
        print(args.profile, len(plans), "cells", sum(q["n"] for p in plans for q in p),
              "requests", "worker", next(iter(current["files"].values()))[:12])
        if args.mode == "DryRun":
            print("Pilot extrapolation excluding startup: %.1f seconds, %.1f MiB" %
                  (sum(q["n"] for p in plans for q in p)*1.61/312184,
                   sum(q["n"] for p in plans for q in p)*221514/312184/2**20))
            return
        if args.minutes < 1 or args.mib < 16:
            raise ValueError("positive time and at least 16 MiB required")
        if args.mode == "Run":
            if folder.exists() and any(folder.iterdir()):
                raise ValueError("use Resume or new folder")
            atomic(path, encode(current))
        elif json.loads(path.read_bytes()) != current:
            raise ValueError("manifest drift")
    meta = json.loads(path.read_bytes())
    if meta["schedule"] != digest(encode(plans)) or meta["profile"] != args.profile:
        raise ValueError("schedule drift")
    for source in [ROOT/"docs/m6-protocol.md", ROOT/"experiments/m314_store.py",
                   *sorted((ROOT/"experiments").glob("m6*.py"))]:
        if digest(source.read_bytes()) != meta["files"][str(source.relative_to(ROOT))]:
            raise ValueError("restore registered evaluator and protocol")
    if args.mode=="Resume" and (folder/"summary.json").exists():
        print("already complete, use Audit or Analyze")
        return
    key = digest(path.read_bytes())
    started = time.monotonic()
    deadline = started+args.minutes*60
    meter = None
    proc = None
    compact = []
    used = sum(p.stat().st_size for p in folder.iterdir())
    try:
        for i, plan in enumerate(plans):
            cell = folder/f"{i:05}.cell"
            failure = cell.with_suffix(".failed")
            tag = f"{key}/{i}"
            try:
                if cell.exists():
                    rows = read(cell, tag)
                elif not running:
                    raise ValueError("missing cell")
                else:
                    if time.monotonic() >= deadline:
                        print("time budget reached, resume at", i)
                        return
                    reserve = 8*1024**2
                    if used+reserve > args.mib*1024**2 or shutil.disk_usage(folder).free < reserve:
                        print("storage budget reached, resume at", i)
                        return
                    if proc is None:
                        segment = folder/f"{i:05}-{time.time_ns()}.energy"
                        meter = counter()
                        before = time.perf_counter_ns()
                        proc = launch()
                        rpc(proc, dict(kind="cheap", arm="resident", n=10, seed=0, cap=4))
                        atomic(folder/f"{i:05}.setup", encode(time.perf_counter_ns()-before))
                    rows = run_cell(proc, plan)
                    save(cell, tag, rows)
                    used += cell.stat().st_size
                compact.extend(reduce_cell(plan, rows))
                if running and failure.exists():
                    failure.rename(failure.with_suffix(f".{time.time_ns()}.recovered"))
            except Exception as err:
                if running:
                    atomic(failure, encode([plan[0], str(err)]))
                raise
    finally:
        if proc:
            proc.stdin.close()
            proc.wait(timeout=10)
            proc.stdout.close()
            atomic(segment, encode(close_counter(meter)))

    summary = summarize(compact, args.profile)
    if args.mode == "Audit":
        original = json.loads((folder/"summary.json").read_bytes())
        if original["identity"]!=key or any(original[k]!=v for k,v in summary.items()):
            raise ValueError("summary mismatch")
        print("independently checked", len(compact), "rows", summary["errors"])
        if any(not k.endswith("/aggressive") for k in summary["errors"]):
            raise ValueError("unexpected disagreements, retain evidence")
        return
    summary.update(reduction_and_run_seconds=time.monotonic()-started, identity=key,
                   package_segments=[json.loads(p.read_bytes()) for p in folder.glob("*.energy")],
                   setup_ns=[json.loads(p.read_bytes()) for p in folder.glob("*.setup")],
                   storage=sum(p.stat().st_size for p in folder.iterdir()))
    output = folder/("analysis.json" if args.mode=="Analyze" else "summary.json")
    atomic(output, encode(summary))
    print("seconds", round(summary["reduction_and_run_seconds"], 2), "bytes", summary["storage"],
          "disagreements", summary["errors"], output)


if __name__ == "__main__":
    with exclusive(BASE/"benchmark.lock"):
        main()
