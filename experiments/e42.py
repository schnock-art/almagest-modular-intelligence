"""One local E4.2 run. Resume only identical inputs, workers and study sources."""
import argparse
import json
import random
import subprocess
from time import perf_counter_ns as now,sleep
from pathlib import Path
import a3
import a3_external as ext
from a2_freeze import Engine,evidence
from e4_jobs import WORKER
import psutil
from e42_data import picture,language,body
from e42_pilot import G,X,S,Q,OCR,pilot
from e42_verify import image
from e42_local import STUDY,server,Meter,payload,inventory,ROOT,digest,encode,atomic
from m314_store import exclusive,signature,save,read

DOC=ROOT/"docs"
MODELS=dict(g=G,x=X,s=S,q=Q)
BLOCKS=["cpu-s","gpu-g","gpu-q","cpu-g","gpu-s","gpu-x"]
BRIDGE=ROOT/"target/release/e42.exe"


def tasks(tag):
    mode,key=tag.split("-")
    jobs=[]
    if key in "gx":
        jobs.extend(("panel"+str(i),a) for i in range(6 if mode=="cpu" else 48)
                    for a in (["ocr","joint"] if key=="g" and mode=="gpu" else ["ocr"]))
    if key!="x":
        for i in range(8 if mode=="cpu" else 88):
            name="scene"+str(i) if i<64 else "control"+str(i-64) if i<80 else "follow"+str(i-80)
            arms=["direct","typed","program"]
            if mode=="gpu" and i<16:
                arms+=["full","compact","free"]
            jobs.extend((name,a) for a in arms)
        if mode=="gpu":
            jobs.extend(("word"+str(i),a) for i in range(16) for a in ("math","number"))
    random.Random(112000).shuffle(jobs)
    if mode=="gpu" and key!="x":
        jobs.extend([("scene0","typed")]*2)
    return jobs


def native(m,cases):
    result={}
    with Engine() as engine,subprocess.Popen([WORKER],stdin=-1,stdout=-1) as w:
        call=a3.rpc(w)
        items=[picture(i)[0] for i in range(48)]
        from e4_jobs import image as fixture
        evidence(engine,fixture(112,372),[0,0,800,400])
        for arm in ("fresh","fixed","reuse"):
            def batch():
                rows=[]
                indices=list(range(48))
                random.Random(112000).shuffle(indices)
                for i in indices:
                    item=items[i]
                    t=now()
                    record=evidence(engine,item,[0,0,800,400])
                    u=now()
                    out=call(arm,record)
                    rows.append(dict(case="panel"+str(i),arm=arm,ns=now()-t,ocr_ns=u-t,record=record,out=out))
                return rows
            meta,rows=m.observe(psutil.Process(w.pid),batch)
            if not isinstance(rows,list):
                raise ValueError(rows)
            result[arm]=[meta,rows]
    with subprocess.Popen([a3.BIN],stdin=-1,stdout=-1) as w:
        call=a3.rpc(w)
        call("source",ext.member_sources())
        rows=[]
        for name,c in cases.items():
            if "scene" in c:
                t=now()
                query=ext.interpret(c["q"],c["scene"]["objects"])
                v=ext.evaluate(call,[query])["answer"] if query else None
                rows.append([name,v,now()-t])
        result["grammar"]=rows
    return result


def session(m,tag,cases,path,info,key):
    mode,k=tag.split("-")
    model=MODELS[k]
    log=path/(tag+".log")
    with server(mode,log) as owner:
        live=inventory()
        if live["version"]!=info["version"] or live["models"][model]["digest"]!=info["models"][model]["digest"]:
            raise ValueError("model drift")
        def check(r):
            if r["model"]!=info["models"][model]["digest"] or (r["vram"]>0)!=(mode=="gpu"):
                raise ValueError("placement")
            return r
        warm=check(m.infer(owner,payload(model,mode,OCR if k in "gx" else "Return only 7+8.",48,
                                         image(11.2,37.2) if k in "gx" else None,threads=12)))
        idle=m.observe(owner,lambda:sleep(3))[0]
        jobs=tasks(tag)
        for j,(name,arm) in enumerate(jobs):
            dest=path/f"{tag}-{j}"
            if dest.exists():
                read(dest,key,verify_only=True)
                continue
            t=now()
            b=body(model,mode,cases[name],arm)
            prep=now()-t
            r=check(m.infer(owner,b))
            r.update(case=name,arm=arm,prep=prep,input=digest(encode(b)))
            save(dest,key,r)
            if j%20==0:
                atomic(path/"progress.json",encode([tag,j+1,len(jobs)]))
    return dict(warm=warm,idle=idle,log=digest(log.read_bytes()))


def run(path):
    files=["experiments/"+p.name for p in Path("experiments").glob("e42*.py") if p.stem not in ("e42_review","e42_audit")]
    info=json.loads((DOC/"e42-models.json").read_bytes())
    key=digest(encode([signature(sorted(files)+["docs/e42-protocol.md","experiments/b1.py","experiments/a3_external.py","perception/sources.py"]),
                       info,[digest(p.read_bytes()) for p in (WORKER,BRIDGE,a3.BIN)]]))
    data=path/"cases"
    if not data.exists():
        cases=language()
        cases.update({"panel"+str(i):picture(i)[1] for i in range(48)})
        save(data,key,cases)
    cases=read(data,key)
    for tag in BLOCKS:
        if any(name not in cases for name,_ in tasks(tag)):
            raise ValueError("incomplete schedule")
    atomic(path/"key",key.encode())
    meter=Meter()
    try:
        for tag in ["native",*BLOCKS]:
            dest=path/tag
            if dest.exists():
                read(dest,key,verify_only=True)
                continue
            print("starting",tag,flush=True)
            r=native(meter,cases) if tag=="native" else session(meter,tag,cases,path,info,key)
            save(dest,key,r)
        atomic(path/"progress.json",encode(["complete"]))
    finally:
        meter.close()


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices="hardware models verify pilot run trace review compare".split())
    cli.add_argument("run",nargs="?",default=2,type=int)
    cli.add_argument("--case",default="scene0")
    a=cli.parse_args()
    if a.run<1:
        cli.error("positive run required")
    path=STUDY/str(a.run)
    if a.action in ("run","pilot"):
        with exclusive(STUDY/"lock"):
            pilot() if a.action=="pilot" else run(path)
    elif a.action in ("models","hardware","verify"):
        print((DOC/("e42-models.json" if a.action=="models" else "e42-hardware.md")).read_text(encoding="utf8"))
    else:
        from e42_review import review
        review(path,a.action,a.case)
