"""CLI comparison without opening the evaluator panel."""
import argparse
import json
import subprocess
import sys
from time import perf_counter_ns as now
from m314_store import BASE,ROOT,read,encode,digest
from l_interface import strict
from language import evidence,require
from l21_semantics import compile_chain,execute


def predictions(path,key,q):
    from l21_worker import translator
    out={}
    for tag in ("legacy","frozen17","rules","diverse2048-17","fallback"):
        f=translator(path,key,tag)
        start=now()
        try:
            chain,p=f(q)
            row=dict(goal=chain[0],entities=chain[1],relations=chain[2],score=p,chain=chain)
        except ValueError as e:
            row=dict(reason=str(e))
        out[tag]=dict(row,ns=now()-start)
    return out


def compare(args):
    from l21 import PY,identity
    cli=argparse.ArgumentParser()
    cli.add_argument("question")
    cli.add_argument("--scene")
    cli.add_argument("--run",type=int,default=2)
    a=cli.parse_args(args)
    require(0<len(a.question)<=384 and a.run>0,"request")
    path=BASE/"l21"/str(a.run)
    key=identity()
    f=path.parent/"original17.npz"
    require(digest(f.read_bytes())==json.loads((ROOT/"docs/l21-original.json").read_bytes())["models"]["17"]["sha"],"frozen drift")
    r=subprocess.run([PY,__file__,str(a.run),key],input=encode(a.question),capture_output=True,check=True)
    rows=json.loads(r.stdout)
    s=None
    if a.scene:
        with open(a.scene,"rb") as fp:
            s=evidence(strict(fp.read(65537)))
    for row in rows.values():
        if "chain" not in row:
            continue
        c=row.pop("chain")
        row["steps"]=compile_chain(c)
        if s:
            row.update(observation=s["source"],digest=s["sha256"])
            try:
                keys={k for attrs in c[1] for k in attrs}
                if c[0] not in ("exist","count"):
                    keys.add(c[0])
                require(all(keys.issubset(o) for o in s["objects"]),"missing_evidence")
                row["answer"]=execute(c,s)
            except ValueError as e:
                row["reason"]=str(e)
    print(json.dumps(rows,indent=2))


if __name__=="__main__":
    print(json.dumps(predictions(BASE/"l21"/str(int(sys.argv[1])),sys.argv[2],json.load(sys.stdin))))
