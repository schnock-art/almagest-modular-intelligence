"""Run inside isolated l2-env."""
import json
import sys
import time
import psutil
from pathlib import Path
from l_learn import fit,Heads,training,TEMPLATES,wording,combinations,held,label,SEEDS
from m314_store import encode,atomic,digest,read,save

path=Path(sys.argv[2])
action=sys.argv[1]
proc=psutil.Process()


def train(tag,seed,width,extra):
    dest=path/(tag+".npz")
    meta=path/(tag+".json")
    if meta.exists():
        if json.loads(meta.read_bytes())["sha"]!=digest(dest.read_bytes()):
            raise ValueError("changed weights")
        return
    info=fit(dest,seed,width,extra)
    info["peak"]=proc.memory_info().peak_wset
    atomic(meta,encode(info))
    print(tag,info["parameters"],[round(v[0],3) for v in info["dev_and_fit_s"]],flush=True)


def load(tag):
    return Heads(path/(tag+".npz"),json.loads((path/(tag+".json")).read_bytes())["sha"])


if action=="pilot":
    for n in (256,2048):
        train("pilot"+str(n),11,n,[])
elif action=="train":
    for seed in SEEDS:
        train(str(seed),seed,2048,[])
    extra=json.loads((path/"extra").read_bytes())
    if extra:
        train("teacher",SEEDS[0],2048,extra)
elif action=="evaluate":
    questions=json.loads((path/"questions").read_bytes())
    out={}
    for tag in [*map(str,SEEDS)]+(["teacher"] if (path/"teacher.json").exists() else []):
        start=time.perf_counter()
        h=load(tag)
        load_s=time.perf_counter()-start
        for flat in [False,True]:
            begin=time.perf_counter()
            preds=h.predict(questions,flat)
            seconds=time.perf_counter()-begin
            out[tag+("-flat" if flat else "")]=dict(seconds=seconds,load_s=load_s,pred=preds)
    atomic(path/"pred",encode(out))
elif action=="bench":
    from language import solve,parse
    from l_study import panels
    from l_eval import generated
    cases=panels(path)[1]
    h=load("17")
    h.predict([cases[0]["q"]])
    print("ready",flush=True)
    for arm in ("rules","heads","flat","wire"):
        input()
        start=time.perf_counter_ns()
        cpu=time.process_time_ns()
        ok=0
        for _ in range(20):
            for c in cases:
                try:
                    g=parse(c["q"]) if arm=="rules" else h.predict([c["q"]],arm=="flat")[0][0]
                    if arm=="wire":
                        g=json.loads(encode(g))
                    data=encode(solve(g,c["scene"]))
                    ok+=int(g==c["goal"])
                except ValueError:
                    data=encode({"status":"refused"})
        print(json.dumps(dict(arm=arm,ns=time.perf_counter_ns()-start,cpu=time.process_time_ns()-cpu,
                              n=20*len(cases),ok=ok,peak=proc.memory_info().peak_wset)),flush=True)
