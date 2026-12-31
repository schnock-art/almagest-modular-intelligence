"""R51/1 operator. Each attempt owns a new private directory."""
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
from r51_check import observations, check

BIN=ROOT/"target/release/r51.exe"
BLOCKS={"Smoke":2,"Pilot":4,"Standard":8,"Comprehensive":32}
BASELINES="lru cost selective vlru valid compact archive fixed".split()
ARMS=BASELINES+["resident","all","adaptive"]


def cells(profile):
    for block in range(BLOCKS[profile]):
        seed=230000+list(BLOCKS).index(profile)*1000+block
        rng=random.Random(seed)
        group=[]
        def pair(k,n,arms,c=4,b=16):
            group.append(((seed,k,n,c,b),rng.sample(arms,len(arms))))
        pair("restore",1,"blind full selective repair reacquire".split())
        pair("experience",64,"retained archived inaccessible removed never transplant equal".split())
        lengths={"Smoke":[100],"Pilot":[1000],"Standard":[100,1000],
                 "Comprehensive":[1,10,100,1000,10000]}[profile]
        for n in lengths:
            for kind in "shift mixed stable cheap season drift hetero".split():
                arms=ARMS+("suspend demote scan reset".split() if kind=="shift" else [])
                pair(kind,n,arms)
            if n in (100,1000):
                pair("season",n,ARMS,2,4)
                pair("hetero",n,ARMS,8,32)
        rng.shuffle(group)
        yield from group


def inputs():
    return [ROOT/"scripts/r51.ps1", ROOT/"docs/r51-protocol.md", ROOT/"Cargo.lock",
            *sorted((ROOT/"src/bin/r51").glob("*.rs")),
            *sorted((ROOT/"experiments").glob("r51*.py")),
            *(ROOT/"experiments"/name for name in ("m6.py","m6_check.py","m6_report.py",
                                                   "m314_store.py","e1_energy.py"))]


def manifest(profile,plans):
    return dict(schema=1,profile=profile,schedule=digest(encode(plans)),
                code={str(p.relative_to(ROOT)):digest(p.read_bytes()) for p in inputs()},
                worker=digest(BIN.read_bytes()),host=[platform.platform(),platform.processor(),sys.version])


def process(folder):
    return subprocess.Popen([BIN],cwd=folder,stdin=-1,stdout=-1)


def invoke(folder,q):
    t=time.perf_counter_ns()
    with process(folder) as proc:
        row=rpc(proc,q)
        proc.stdin.close()
        if proc.wait(timeout=20):
            raise ValueError("worker failure")
    row["process"]=time.perf_counter_ns()-t
    return row


def measure(plan,folder):
    import psutil
    q,arms=plan
    s,k,n,c,b=q
    def query(a):
        return dict(kind=k,arm=a,seed=s,n=n,cap=c,cold=b)
    result={}
    start=time.perf_counter_ns()
    if k=="restore":
        result["writer"]=invoke(folder,dict(query("prepare"),kind="prepare"))
        for a in arms:
            result[a]=invoke(folder,query(a))
    elif k=="experience":
        x,y=observations(s)
        for a in arms:
            private=folder/a
            private.mkdir()
            exposure=None
            if a!="never":
                exposure=invoke(private,dict(query(a),kind="learn",seed=0,n=x,cold=y))
            program=181 if a in ("removed","never","equal") else exposure["program"]
            # No observation, label or block identifier in deprived exam payload.
            exam=dict(kind=k,arm=a,seed=program,cap=1,n=x if a=="retained" else 1,
                      cold=y if a=="retained" else 1)
            result[a]=invoke(private,exam)
            result[a]["learn_ns"]=exposure["process"] if exposure else 0
            if program==181:
                # Only after the sealed examination, supply observations anew.
                retry=invoke(private,dict(query("relearn"),kind="learn",seed=0,n=x,cold=y))
                result[a]["retry"]=retry
    else:
        with process(folder) as proc:
            rpc(proc,dict(query("resident"),seed=0,n=5))
            result["setup"]=time.perf_counter_ns()-start
            p=psutil.Process(proc.pid)
            for a in arms:
                t=p.cpu_times()
                result[a]=rpc(proc,query(a))
                u=p.cpu_times()
                result[a]["cpu"]=round(((u.user-t.user)+(u.system-t.system))*1e9)
                result[a]["rss"]=p.memory_info().rss
            proc.stdin.close()
            if proc.wait(timeout=20):
                raise ValueError("worker failure")
    result["files"]={str(p.relative_to(folder)):digest(p.read_bytes()) for p in folder.rglob("*") if p.is_file()}
    return result


def audit_cell(plan,data,folder):
    q,arms=plan
    files={str(p.relative_to(folder)):digest(p.read_bytes()) for p in folder.rglob("*") if p.is_file()}
    if data["files"]!=files:
        raise ValueError("archive drift")
    if q[1]=="restore":
        from m6_check import distance
        expected=[[q[0],i,1,1,distance(q[0]+i,480+i)] for i in range(8)]
        blob=(folder/"snapshot").read_bytes()
        if json.loads(blob)!=expected or (folder/"partial").read_bytes()!=blob[:len(blob)//2]:
            raise ValueError("source snapshot")
        expected[q[0]%8][4]=(expected[q[0]%8][4]+1)%181
        if json.loads((folder/"bad").read_bytes())!=expected:
            raise ValueError("fault injection")
    if q[1]=="experience" and (list(files)!=[str(Path("archived")/"experience")] or
            json.loads((folder/"archived"/"experience").read_bytes())!=observations(q[0])):
        raise ValueError("unexpected experience access")
    rows=[]
    for a in arms:
        r=data[a]
        stats=check(q,a,r)
        if q[1]=="experience" and a in ("removed","never","equal"):
            if r["retry"]["program"]!=sum(observations(q[0]))%181:
                raise ValueError("failed reacquisition")
            stats["relearn_process"]=r["retry"]["process"]
        if stats["wall"]>r["rpc"]:
            raise ValueError("worker clock")
        stats.update({key:r[key] for key in ("rpc","cpu","rss","process","learn_ns") if key in r})
        rows.append((q,a,stats))
    return rows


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
    from r51_report import summarize
    path=folder/"manifest.json"
    run=args.mode in ("Run","Resume")
    if run or args.mode in ("DryRun","Preflight"):
        import psutil
        if sys.version_info<(3,10):
            raise RuntimeError("use M4 Python 3.10+")
        meta=manifest(args.profile,plans)
        meta["psutil"]=psutil.__version__
        units=sum(q[2]*len(arms) for q,arms in plans)
        print(args.profile,len(plans),"cells",units,"scheduled units",meta["worker"][:12],psutil.__version__)
        if not run:
            print("Pilot linear estimate",round(units*5.97/413812,1),"s",
                  round(units*1612049/413812/2**20,1),"MiB before filesystem overhead")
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
        if set(out["errors"])-{"blind"} or out["unsafe"]:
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
