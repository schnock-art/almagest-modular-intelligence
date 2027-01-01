"""I5/1 operator. Each attempt owns a new private directory."""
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
from m6 import rpc, counter, close_counter
from i5_tasks import cells, measure, audit_cell, CHECK

BIN=ROOT/"target/release/a45.exe"
BLOCKS=("Smoke","Pilot","Standard","Comprehensive")


def inputs():
    return [ROOT/"scripts/i5.ps1",ROOT/"docs/i5-protocol.md",ROOT/"Cargo.lock",
            ROOT/"src/bin/a45.rs",ROOT/"src/bin/i5.rs",ROOT/"Cargo.toml",
            *sorted((ROOT/"experiments").glob("i5*.py")),ROOT/"src/shortcut.rs",
            *sorted((ROOT/"experiments").glob("a45*.py")),
            *(ROOT/"experiments"/name for name in ("m6.py","m6_check.py","m6_report.py",
                "analog.py","a12.py","m314_store.py","e1_energy.py"))]


def manifest(profile,plans):
    return dict(schema=1,profile=profile,schedule=digest(encode(plans)),
                code={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in inputs()},
                worker=digest(BIN.read_bytes()+CHECK.read_bytes()),host=[platform.platform(),platform.processor(),sys.version])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices="Preflight DryRun Status Run Resume Audit Analyze".split())
    parser.add_argument("profile",choices=BLOCKS)
    parser.add_argument("folder",type=Path)
    parser.add_argument("minutes",type=int)
    parser.add_argument("mib",type=int)
    args=parser.parse_args()
    folder=args.folder.resolve()/args.profile
    if ROOT in folder.parents or any((p/".git").exists() for p in [folder,*folder.parents]):
        raise ValueError("private path outside all checkouts required")
    plans=list(cells(args.profile))
    if args.mode=="Status":
        print(len(list(folder.glob("*.cell"))),"of",len(plans),"complete", (folder/"summary.json").exists())
        for p in folder.glob("*.failed"):
            print(p.name,p.read_text()[:180])
        return
    from i5_report import summarize
    path=folder/"manifest.json"
    run=args.mode in ("Run","Resume")
    if run or args.mode in ("DryRun","Preflight"):
        import psutil
        if sys.version_info<(3,10):
            raise RuntimeError("use M4 Python 3.10+")
        meta=manifest(args.profile,plans)
        meta["psutil"]=psutil.__version__
        units=sum(q[2] for q in plans)
        print(args.profile,len(plans),"cells",units,"scheduled units",meta["worker"][:12],psutil.__version__)
        if not run:
            print("Conservative planning allowance",round(units*.25+len(plans)*.25,1),"s estimate, disk reserve",16+len(plans)*2,"MiB")
            return
        if args.minutes<1 or args.mib<32:
            raise ValueError("require positive minutes and >=32 MiB")
        if args.mode=="Run":
            if folder.exists() and any(folder.iterdir()):
                raise ValueError("existing campaign, use Resume")
            atomic(path,encode(meta))
        elif json.loads(path.read_bytes())!=meta:
            raise ValueError("worker, source or host drift")
        if (folder/"summary.json").exists():
            print("complete")
            return
    meta=json.loads(path.read_bytes())
    if meta["schedule"]!=digest(encode(plans)) or meta["profile"]!=args.profile:
        raise ValueError("plan drift")
    for p in inputs():
        if meta["code"][str(p.relative_to(ROOT))]!=digest(p.read_bytes()):
            raise ValueError("source drift")
    key=digest(path.read_bytes())
    used=sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
    started=time.monotonic()
    meter=None
    rows=[]
    setup=writer=0
    try:
        for i,plan in enumerate(plans):
            cell=folder/f"{i:05}.cell"
            tag=f"{key}/{i}"
            failed=cell.with_suffix(".failed")
            try:
                if cell.exists():
                    data=read(cell,tag)
                    attempt=folder/data["attempt"]
                elif run:
                    reserve=16*2**20
                    if (used+reserve>args.mib*2**20 or shutil.disk_usage(folder).free<reserve
                            or time.monotonic()-started>=args.minutes*60):
                        print("budget reached, resume at",i)
                        return
                    if meter is None:
                        segment=folder/f"{time.time_ns()}.energy"
                        meter=(counter(),)
                    attempt=folder/f"{i:05}-{time.time_ns()}"
                    attempt.mkdir()
                    data=measure(plan,attempt)
                    data["attempt"]=attempt.name
                    save(cell,tag,data)
                    used+=cell.stat().st_size+sum(p.stat().st_size for p in attempt.rglob("*") if p.is_file())
                else:
                    raise ValueError("missing cell")
                setup+=data.get("setup",0)
                writer+=data.get("writer",{}).get("process",0)
                rows.extend(audit_cell(plan,data,attempt))
                if run and failed.exists():
                    failed.rename(failed.with_suffix(f".{time.time_ns()}.recovered"))
            except Exception as err:
                if run:
                    atomic(failed,encode([plan[0],str(err)]))
                raise
    finally:
        if meter:
            atomic(segment,encode(close_counter(meter[0])))
    out=summarize(rows,args.profile)
    out.update(identity=key,setup_ns=setup,writer_ns=writer,
               gross_segments=[json.loads(p.read_bytes()) for p in sorted(folder.glob("*.energy"))])
    if args.mode=="Audit":
        saved=json.loads((folder/"summary.json").read_bytes())
        if any(saved[k]!=v for k,v in out.items()):
            raise ValueError("reduction mismatch")
        print("checked",len(rows),"rows",out["errors"])
        if out["errors"] or out["unsafe"]:
            raise ValueError("unexpected errors")
        return
    out.update(seconds=time.monotonic()-started,bytes=used)
    output=folder/("summary.json" if run else "analysis.json")
    atomic(output,encode(out))
    print(output,round(out["seconds"],2),"s",used,"bytes",out["errors"])


if __name__=="__main__":
    if sys.argv[1:2]==["Status"]:
        main()
    else:
        with exclusive(BASE/"benchmark.lock"):
            main()
