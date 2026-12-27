"""Isolated sklearn worker. Timed boundaries controlled by M4 parent."""
import sys
import time
import json
import psutil
from l21_freeze import DIR,predict,restore
from l21_model import build,model,SEEDS
from l21_semantics import route,deterministic,from_goal
from l21_eval import one,alternatives,complexity,sort,graph,ceiling
from l_open import rules
from l_learn import Heads
from m314_store import BASE,read,save,atomic,digest,encode

ROUTES=["fallback","confidence","agreement","resolve"]


def jobs():
    for seed in SEEDS:
        for width in (512,2048):
            for style in ("repeat","diverse"):
                yield f"{style}{width}-{seed}",(width,style,seed)
        for style in ("random","active"):
            yield f"{style}-{seed}",(2048,style,seed)


def train(path,key):
    for tag,args in jobs():
        dest=path/tag
        binary=path/(tag+".npz")
        if not dest.exists():
            save(dest,key,build(binary,*args))
        if digest(binary.read_bytes())!=read(dest,key)["sha"]:
            raise ValueError("checkpoint")


def translator(path,key,tag):
    if tag=="rules":
        return lambda q:(deterministic(q),1.)
    if tag=="legacy":
        return lambda q:(from_goal(rules(q)),1.)
    if tag.startswith("frozen"):
        f=DIR/("original"+tag[6:]+".npz")
        frozen=restore(f)
        return lambda q:(from_goal(predict(frozen,q)),1.)
    if tag=="closed":
        sha=json.loads((BASE/"language/1/17.json").read_bytes())["sha"]
        closed=Heads(BASE/"language/1/17.npz",sha)
        return lambda q:(from_goal(closed.predict([q])[0][0]),1.)
    name="diverse2048-17" if tag in ROUTES else tag
    f=path/(name+".npz")
    if digest(f.read_bytes())!=read(path/name,key)["sha"]:
        raise ValueError("model checksum")
    h=model(f)
    if tag in ROUTES:
        return lambda q:route(tag,q,lambda:deterministic(q),lambda:h(q))
    return h


def main(path,key):
    proc=psutil.Process()
    panel=None
    print("ready",flush=True)
    for line in sys.stdin:
        job=line.strip()
        t=time.process_time()
        data={}
        if job=="train":
            train(path,key)
        elif job=="panel":
            panel=read(path/"panel",key)
            ext,stress,amb=panel
            for c in ext+stress:
                if graph(c["p"],c["s"],sort(c["p"]))!=c["gold"]:
                    raise ValueError("invalid evaluator")
        elif job.startswith("time-"):
            f=translator(path,key,job[5:])
            sample=(ext[::4]+stress[::3])
            from random import Random
            Random(861).shuffle(sample)
            for c in sample[:20]:
                one(c,f)
            data["sample"]=[one(c,f)[:5] for c in sample]
        else:
            load_start=time.perf_counter_ns()
            f=translator(path,key,job)
            data["load_ns"]=time.perf_counter_ns()-load_start
            rows=[one(c,f,True) for c in ext+stress]
            proposed=0
            for c in amb:
                try:
                    f(c["bad"])
                    proposed+=1
                except ValueError:
                    pass
            save(path/("rows-"+job),key,[rows,proposed])
        data.update(cpu=time.process_time()-t,peak=proc.memory_info().peak_wset)
        print(json.dumps(data),flush=True)


if __name__=="__main__":
    main(DIR/sys.argv[1],sys.argv[2])
