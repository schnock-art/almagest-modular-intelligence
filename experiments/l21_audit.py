"""Recreate selected predictions without labels and replay via a separate interpreter."""
import json
import subprocess
import sys
from collections import Counter
from m314_store import BASE,ROOT,encode,digest,read,save,atomic
from l21_semantics import compile_chain
from l21_eval import worlds

ARMS=["legacy","frozen17","rules","diverse2048-17","fallback"]


def reproduce(path,key):
    from l21_worker import translator
    qs=json.load(sys.stdin)
    predictions={}
    for tag in ARMS:
        f=translator(path,key,tag)
        rows=[]
        for q in qs:
            try:
                c,p=f(q)
                rows.append(compile_chain(c))
            except ValueError:
                rows.append(None)
        predictions[tag]=rows
    save(path/"replay",key,predictions)


def signature(program):
    # Group contiguous constraints by semantic scope, independent of filter order.
    result=[]
    for op,refs,params in program:
        if op.startswith("filter_"):
            if not result or type(result[-1])!=set:
                result.append(set())
            result[-1].add((op,params[0]))
        else:
            result.append((op,params))
    return result


def audit(path,key):
    from e42_audit import interpret
    from l21 import PY
    ext,stress,amb=read(path/"panel",key)
    cases=ext+stress
    check=lambda condition: None if condition else fail()
    check(len({c["group"] for c in ext})==2048)
    check(len({c["group"] for c in stress})==512)
    check(all(interpret(c["s"],c["p"])==c["gold"] for c in cases))
    original=path.parent/"1/panel"
    if original.exists():
        check((path/"panel").read_bytes()[64:]==original.read_bytes()[64:])
    else:
        check(digest(encode([ext,stress,amb]))==json.loads((ROOT/"docs/l21-results.json").read_bytes())["panel_sha"])
    subprocess.run([PY,__file__,"predict",path.name,key],input=encode([c["q"] for c in cases]),check=True)
    r=read(path/"replay",key)
    summary={}
    for tag,preds in r.items():
        rows,_=read(path/("rows-"+tag),key)
        accidental=Counter()
        for c,p,row in zip(cases,preds,rows,strict=True):
            y=None
            if p:
                keys=[op.split("_")[1] for op,_,_ in p if op.startswith(("filter_","query_"))]
                if all(all(k in o for k in keys) for o in c["s"]["objects"]):
                    y=interpret(c["s"],p)
            faithful=y==c["gold"] and signature(p)==signature(c["p"])
            check(row[:3]==[faithful,y==c["gold"],y!=None])
            if y==c["gold"] and not faithful:
                disagreed=False
                for s,gold in worlds(c):
                    check(interpret(s,c["p"])==gold)
                    if interpret(s,p)!=gold:
                        disagreed=True
                check(disagreed==row[-1])
                accidental["challenged"]+=1
                accidental["wrong"]+=disagreed
        summary[tag]=dict(accidental)
    print(summary)
    atomic(path/"audit.json",encode(summary))


def fail():
    raise ValueError("independent replay mismatch")


if __name__=="__main__":
    if sys.argv[1]=="predict":
        reproduce(BASE/"l21"/sys.argv[2],sys.argv[3])
    else:
        from l21 import identity
        audit(BASE/"l21"/str(int(sys.argv[1])),identity())
