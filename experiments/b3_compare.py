# SPDX-License-Identifier: MPL-2.0
import argparse
import json
import sqlite3
from pathlib import Path
from collections import Counter
from b3_exam import save

def load(folder):
    with sqlite3.connect((folder/"cases.sqlite3").resolve().as_uri()+"?mode=ro",uri=True) as db:
        identity=json.loads(db.execute("select config from identity").fetchone()[0])
        rows={(i,r):v for i,b in db.execute("select id,body from cases") for r,v in json.loads(b).items()}
    db.close()
    return identity, rows

def compare(ref, cand):
    a,x=load(ref)
    b,y=load(cand)
    for k in ("seed","panel","evaluator"):
        if a[k]!=b[k]: raise ValueError("incompatible "+k)
    groups={}
    for i,r in sorted(x.keys() & y.keys()):
        family="spatial" if i%2 else "mathematics"
        g=groups.setdefault(family+"/"+r,Counter())
        before,after=x[i,r],y[i,r]
        g["paired"]+=1
        g["gained"]+=after["ok"] and not before["ok"]
        g["lost"]+=before["ok"] and not after["ok"]
        g["commitment_delta"]+=after["committed"]-before["committed"]
        g["wall_delta_s"]+=after["seconds"]-before["seconds"]
    return dict(reference=a,candidate=b,paired=groups,reference_only=len(x.keys()-y.keys()),
                candidate_only=len(y.keys()-x.keys()),scope="fixed regression")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("reference","candidate","output"): p.add_argument(n,type=Path)
    a=p.parse_args()
    save(a.output,compare(a.reference,a.candidate))

