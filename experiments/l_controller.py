"""Opt-in L2 experiment driver. Training subprocess only sees generated demonstrations."""
import json
import subprocess
import random
from time import perf_counter_ns as now
from m314_store import ROOT,encode,digest,atomic,read,save,signature
from l_learn import SEEDS,training,label
from l_study import panels
from language import parse,solve
from e42_bridge import decode,compile_request,score
from e42_local import Q,server,Meter,payload,inventory
from e42_data import body
from e42_review import resources
from l_data import lift

PY=ROOT/"target/l2-env/Scripts/python.exe"
FILES=["experiments/"+s+".py" for s in ("l_learn","l_eval","l_fit","l_controller","l_graph","language","l_data","l_study","e42_bridge","e42_data","e42_local")]+["docs/l2-protocol.md"]


def fit(path,action):
    return [PY,ROOT/"experiments/l_fit.py",action,path]


def collect(path,key,name,jobs):
    from e42_pilot import Q as model
    dest=path/name
    if dest.exists():
        return read(dest,key)
    m=Meter()
    try:
        with server("gpu",path/(name+".log")) as owner:
            expected=json.loads((ROOT/"docs/e42-models.json").read_bytes())
            info=inventory()
            sha=expected["models"][model]["digest"]
            if info["version"]!=expected["version"] or info["models"][model]["digest"]!=sha:
                raise ValueError("backend drift")
            warm=m.infer(owner,payload(Q,"gpu","Return only 2+3.",8,threads=12))
            records=[]
            for i,(c,arm) in enumerate(jobs):
                f=path/f"{name}-{i}"
                if not f.exists():
                    t=now()
                    b=body(Q,"gpu",c,arm)
                    prep=now()-t
                    r=m.infer(owner,b)
                    if r["model"]!=sha or not r["vram"]:
                        raise ValueError("placement")
                    r.update(prep=prep,arm=arm)
                    save(f,key,r)
                records.append(read(f,key))
        if "offloaded 29/29" not in (path/(name+".log")).read_text(errors="replace"):
            raise ValueError("backend log")
        save(dest,key,[warm,records])
        return warm,records
    finally:
        m.close()


def text(r):
    return "" if r["error"] or r["done_reason"]=="length" else r["response"] or ""


def typed(r):
    try:
        p=compile_request(decode(text(r),["op","a","b"]),"typed")
        return lift(p[0]) if p else None
    except ValueError:
        return None


def train(path,key):
    examples=[(q.replace("How many","Can you count").replace("Are there any","Do you detect any"),t)
              for q,t in training() if t[0]!="none" and q.startswith(("How many","Are there any"))]
    random.Random(21).shuffle(examples)
    examples=examples[:24]
    warm,rr=collect(path,key,"teacher_samples",[({"q":q},"typed") for q,t in examples])
    verified=[(q,t) for (q,t),r in zip(examples,rr) if typed(r)==label(t)]
    atomic(path/"extra",encode(verified))
    if not (path/"training").exists():
        m=Meter()
        try:
            meta,_=m.observe(None,lambda:subprocess.run(fit(path,"train"),check=True))
        finally:
            m.close()
        save(path/"training",key,meta)
    print("teacher accepted",len(verified))


def cases(path):
    from l_eval import generated,BAD
    broad,simple,*_=panels(path)
    return generated(),simple,broad,BAD


def evaluate(path,key):
    synth,simple,broad,bad=cases(path)
    inputs=[c["q"] for c in synth+simple+broad]+bad
    atomic(path/"questions",encode(inputs))
    subprocess.run(fit(path,"evaluate"),check=True)
    jobs=[(c,a) for c in simple for a in ("direct","typed")]
    random.Random(314).shuffle(jobs)
    collect(path,key,"test",jobs)
    if not (path/"bench").exists():
        m=Meter()
        data=[]
        try:
            with subprocess.Popen(fit(path,"bench"),stdin=-1,stdout=-1) as worker:
                if worker.stdout.readline().strip()!=b"ready":
                    raise ValueError("worker startup")
                def request():
                    worker.stdin.write(b"1\n")
                    worker.stdin.flush()
                    return json.loads(worker.stdout.readline())
                for arm in ("rules","heads","flat","wire"):
                    meta,r=m.observe(None,request)
                    if r.get("arm")!=arm:
                        raise ValueError(r)
                    data.append([r,meta])
        finally:
            m.close()
        save(path/"bench",key,data)
    print("complete")


def run(action,path,args):
    if action=="pilot":
        subprocess.run(fit(path,"pilot"),check=True)
        return
    key=digest(encode([signature(FILES),digest((path/"panels").read_bytes())]))
    if (path/"l2key").exists() and (path/"l2key").read_text()!=key:
        raise ValueError("new run required")
    atomic(path/"l2key",key.encode())
    if action=="train":
        train(path,key)
    elif action=="evaluate":
        evaluate(path,key)
    elif action in ("trace","compare"):
        from l_review import review
        review(path,key,int(args[0]) if args else 0,action=="trace")
    else:
        raise ValueError("action")
