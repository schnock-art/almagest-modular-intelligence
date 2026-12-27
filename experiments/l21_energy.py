"""Longer post-hoc counter windows repeating the warm sample without caching."""
import json
import subprocess
import sys
import random
from time import perf_counter,process_time
from m314_store import BASE,ROOT,read,encode,atomic,exclusive

TAGS=["rules","frozen17","diverse2048-17","fallback"]


def worker(path,key):
    from l21_worker import translator
    from l21_eval import one
    ext,stress,_=read(path/"panel",key)
    sample=ext[::4]+stress[::3]
    random.Random(861).shuffle(sample)
    for tag in TAGS:
        f=translator(path,key,tag)
        for c in sample[:20]:
            one(c,f)
        print(tag,flush=True)
        input()
        start=perf_counter()
        cpu=process_time()
        n=hits=answers=0
        while perf_counter()-start<2:
            for c in sample:
                r=one(c,f)
                hits+=r[0]
                answers+=r[1]
            n+=len(sample)
        print(json.dumps(dict(n=n,semantic=hits,correct=answers,worker_cpu=process_time()-cpu)),flush=True)


def measure(path,key):
    from l21 import PY
    from e42_local import Meter
    from e42_review import resources
    m=Meter()
    data={}
    try:
        with subprocess.Popen([PY,__file__,"worker",key],stdin=-1,stdout=-1) as p:
            for tag in TAGS:
                if p.stdout.readline().decode().strip()!=tag:
                    raise ValueError("startup")
                def run():
                    p.stdin.write(b"go\n")
                    p.stdin.flush()
                    return json.loads(p.stdout.readline())
                meta,d=m.observe(None,run)
                data[tag]=dict(d,**resources([meta]))
                print(tag,d,meta["pkg"],data[tag]["gpu_J"])
    finally:
        m.close()
    atomic(path/"energy.json",encode(data))


if __name__=="__main__":
    path=BASE/"l21/2"
    if sys.argv[1:]:
        worker(path,sys.argv[2])
    else:
        from l21 import identity
        with exclusive(path.parent/"lock"):
            if (path/"energy.json").exists():
                raise ValueError("record exists")
            measure(path,identity())
