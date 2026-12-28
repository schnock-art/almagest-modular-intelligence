"""Fixed translator bank. The fitting environment receives questions only."""
import sys
import json
import time
from m314_store import ROOT,BASE,read,digest,encode,save
from l22_graph import plan,signature
from l22_parse import translate
from l21_semantics import compile_chain,deterministic
from l21_eval import ceiling,sort
from l_data import rank
import b1

SEEDS=[17,43,79]


def sample():
    b1.prepare("clevr")
    g=b1.groups("clevr","val")
    old=set()
    for tier in ("regression","milestone"):
        old.update(b1.choose("clevr",tier,b1.registry("clevr"),g,set())[0])
    for key,n in [(98410,192),("a4",256),("a41",320),("e42",80)]:
        old.update(sorted(g.keys()-old,key=lambda k:digest(encode(["clevr",key,k] if key==98410 else [key,k])))[:n])
    old.update(sorted(g.keys()-old,key=rank)[:703])
    for tag,n in [("L21",2048)]:
        old.update(sorted(g.keys()-old,key=lambda k:digest(encode([tag,k])))[:n])
    if len(old)!=3887:raise ValueError("historical exclusions")
    order=lambda k:digest(encode(["L22",k]))
    rows=[]
    for k in sorted(g.keys()-old,key=order)[:768]:
        s,q=min(g[k],key=lambda x:order(x[1]["question_index"]))
        rows.append(dict(id=k,family=q["question_family_index"],q=q["question"],gold=q["answer"],
            p=b1.plan(q["program"]),s=dict(objects=s["objects"],relationships=s["relationships"],frame="observer",complete=True)))
    return rows


def predictions(data):
    from l21_model import model
    from l21_freeze import restore,predict
    from l21_semantics import from_goal
    manifest=json.loads((ROOT/"docs/l21-results.json").read_bytes())
    folder=BASE/"l21"
    bank={}
    def timed(f):
        t=time.perf_counter_ns()
        try:
            p,c=f()
            return [p,c,time.perf_counter_ns()-t]
        except ValueError:
            return [None,0,time.perf_counter_ns()-t]
    def put(name,fn):
        bank[name]=[timed(lambda:fn(q)) for q in data]
    put("linear",lambda q:(compile_chain(deterministic(q)),1.))
    put("expanded",translate)
    path=folder/"original17.npz"
    if digest(path.read_bytes())!=json.loads((ROOT/"docs/l21-original.json").read_bytes())["models"]["17"]["sha"]:
        raise ValueError("original")
    frozen=restore(path)
    put("frozen",lambda q:(compile_chain(from_goal(predict(frozen,q))),1.))
    for width in (512,2048):
        for seed in SEEDS:
            tag=f"diverse{width}-{seed}"
            path=folder/"2"/(tag+".npz")
            if digest(path.read_bytes())!=manifest["models"][tag]["sha"]:
                raise ValueError("checkpoint")
            heads=model(path)
            put("linear-"+tag,lambda q:(compile_chain(heads(q)[0]),1.))
            put("expanded-"+tag,lambda q:translate(q,heads))
    for name in ("fallback","confidence","agree"):
        combined=[]
        for a,b in zip(bank["expanded"],bank["expanded-diverse2048-17"]):
            start=time.perf_counter_ns()
            if name=="fallback": chosen=a if a[0] else b
            elif name=="confidence":chosen=b if b[1]>=.8 else a
            else:chosen=a if a[0] and b[0] and signature(a[0])==signature(b[0]) else [None,0]
            combined.append([*chosen[:2],time.perf_counter_ns()-start+a[2]+(0 if name=="fallback" and a[0] else b[2])])
        bank[name]=combined
    return bank


if __name__=="__main__":
    rows=predictions(json.load(sys.stdin))
    save(BASE/"l22"/str(int(sys.argv[1]))/"pred",sys.argv[2],rows)
