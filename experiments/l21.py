"""L2.1 release CLI. M4 measures isolated CPU worker windows."""
import argparse
import json
import subprocess
import time
from m314_store import BASE,ROOT,atomic,encode,exclusive,digest,signature,save,read
from l21_panel import seal
from e42_local import Meter

DIR=BASE/"l21"
PY=ROOT/"target/l2-env/Scripts/python.exe"
FILES=["experiments/l21"+n+".py" for n in ("","_panel","_eval","_model","_semantics","_worker","_freeze")]
FILES+=["docs/l21-protocol.md","docs/l21-original.json","experiments/l_open.py","experiments/l_graph.py","experiments/b1.py"]
SEEDS=[17,43,79]
BEST="diverse2048-17"
TAGS=["rules","legacy","closed",*["frozen"+str(s) for s in SEEDS]]
TAGS+=[f"{n}-{s}" for s in SEEDS for n in ("repeat512","diverse512","repeat2048","diverse2048","active","random")]
TAGS+=["fallback","confidence","agreement","resolve"]
TIMED=["rules","legacy","frozen17",BEST,"fallback","agreement"]


def identity():
    return digest(encode(signature(FILES)))


def worker(path,key,training):
    receipt=json.loads((ROOT/"docs/l21-original.json").read_bytes())
    for seed,d in receipt["models"].items():
        if digest((DIR/f"original{seed}.npz").read_bytes())!=d["sha"]:
            raise ValueError("frozen model drift")
    if signature(list(receipt["sources"]))!=receipt["sources"]:
        raise ValueError("historical code drift")
    if not (path/"panel").exists():
        raise ValueError("seal first")
    read(path/"panel",key,verify_only=True)
    jobs=["train"] if training else ["panel",*TAGS,*["time-"+k for k in TIMED]]
    m=Meter()
    try:
        t=time.perf_counter()
        with subprocess.Popen([PY,ROOT/"experiments/l21_worker.py",path.name,key],stdin=-1,stdout=-1) as p:
            if p.stdout.readline().strip()!=b"ready":
                raise ValueError("worker unavailable")
            startup=time.perf_counter()-t
            for job in jobs:
                dest=path/("meta-"+job)
                if dest.exists() and job!="panel":
                    read(dest,key,verify_only=True)
                    continue
                def send():
                    p.stdin.write(job.encode()+b"\n")
                    p.stdin.flush()
                    return json.loads(p.stdout.readline())
                meta,out=m.observe(None,send)
                if "peak" not in out:
                    raise ValueError(out)
                if not dest.exists():
                    save(dest,key,[out,meta,startup])
                atomic(path/"progress",encode([job,meta["ns"]]))
            p.stdin.close()
            if p.wait(timeout=20):
                raise ValueError("worker failed")
    finally:
        m.close()
    print("complete",len(jobs))


def main(args):
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices="pilot seal train evaluate review compare trace contribute".split())
    cli.add_argument("run",type=int,nargs="?",default=1)
    cli.add_argument("--case",type=int,default=0)
    cli.add_argument("--file")
    a=cli.parse_args(args)
    if a.run<1:
        cli.error("positive run")
    path=DIR/str(a.run)
    with exclusive(DIR/"lock"):
        key=identity()
        if a.action=="pilot":
            subprocess.run([PY,ROOT/"experiments/l21_freeze.py"],check=True)
        elif a.action=="seal":
            print("sealed",seal(path,key))
        elif a.action in ("train","evaluate"):
            worker(path,key,a.action=="train")
        elif a.action=="contribute":
            from l21_blind import contribute
            contribute(a.file)
        else:
            from l21_review import review
            review(path,key,a.case if a.action=="trace" else None)
