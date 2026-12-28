"""Diagnostic replay. Separate required-row verification from acquisition cost."""
import sys
import json
import subprocess
import time
from collections import Counter
from m314_store import BASE,ROOT,read,encode,atomic,exclusive


def language(key):
    from l22_parse import translate
    from l22_graph import run
    from l21_model import model
    import psutil
    import numpy as np
    cases=read(BASE/"l22/1/cases",key)
    heads=model(BASE/"l21/2/diverse2048-17.npz")
    for tag,h in [("rules",None),("heads",heads)]:
        print(tag,flush=True)
        input()
        start=time.perf_counter()
        cpu=time.process_time()
        n=0
        while time.perf_counter()-start<2:
            for c in cases:
                try:
                    p,_=translate(c["q"],h)
                    y=run(p,c["s"])
                except ValueError:y=None
                encode(y)
            n+=1
        print(json.dumps(dict(repeats=n,worker_cpu=time.process_time()-cpu,
                              peak=psutil.Process().memory_info().peak_wset)),flush=True)


def measure():
    from l23 import identity,Engine,Meter
    from l21 import PY
    from l3_trial import instruments
    from l3_ground import decide,acquire,context,parse,needs
    from e42_review import resources
    path=BASE/"l3/1"
    key=identity("l3")
    result={}
    def record(meta):
        r=resources([meta])
        r.pop("gpu_J")
        return r
    m=Meter()
    try:
        with subprocess.Popen([PY,__file__,identity("l22")],stdin=-1,stdout=-1) as p:
            for tag in ("rules","heads"):
                if p.stdout.readline().decode().strip()!=tag:raise RuntimeError("worker")
                def request():
                    p.stdin.write(b"go\n")
                    p.stdin.flush()
                    return json.loads(p.stdout.readline())
                meta,v=m.observe(None,request)
                result[tag]=dict(**record(meta),**v)
        _,rows=read(path/"select",key)
        images=[instruments(i)[0] for i in range(48)]
        with Engine() as engine:
            def batch():
                outcomes=[]
                for r in rows:
                    rgb=images[r["id"]]
                    g=parse(r["q"])
                    ctx=context(rgb,r["id"]+1)
                    ev=acquire(engine,rgb,g,ctx)
                    ev["tokens"]=[t for t in ev["tokens"] if t["row"] in needs(g)]
                    y=decide(g,ev,ctx)
                    encode(dict(goal=g,evidence=ev,result=y))
                    outcomes.append(y)
                return outcomes
            meta,values=m.observe(None,batch)
            result["full_required_only"]=dict(**record(meta),differences=sum(encode(r["result"])!=encode(y) for r,y in zip(rows,values,strict=True)),
                tuple_differences=sum(r["result"]!=y for r,y in zip(rows,values,strict=True)))
    finally:m.close()
    print(result)
    atomic(path/"cost2.json",encode(result))


if __name__=="__main__":
    if len(sys.argv)>1:language(sys.argv[1])
    else:
        with exclusive(BASE/"l23.lock"):
            if (BASE/"l3/1/cost2.json").exists():raise ValueError("preserve diagnostic")
            measure()
