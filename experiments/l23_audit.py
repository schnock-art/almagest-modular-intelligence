"""Check fresh panel isolation, independent execution and visual accounting."""
import json
from collections import Counter
from fractions import Fraction
import sys
from e42_audit import interpret,check
from l23 import BASE,identity,read,save,encode
from l23_review import decision,probes
from l3_data import labels,readings,ASK
from l21_eval import ceiling
from m314_store import atomic


def audit_language(path,key):
    from l21 import identity as old
    history=read(BASE/"l21/2/panel",old())[0]
    counts=Counter()
    for c in history:
        if not ceiling(c["p"]):
            ops=[o for o,a,b in c["p"]]
            counts[next((o for o in ops if o in ("union","intersect") or o.startswith("same_")),ops[-1])]+=1
            check(interpret(c["s"],c["p"])==c["gold"],"history")
    cases=read(path/"cases",key)
    check(len({c["id"] for c in cases}-{c["group"] for c in history})==768,"overlap")
    for c in cases:
        check(interpret(c["s"],c["p"])==c["gold"],"reference")
    pred=read(path/"pred",key)
    review=json.loads((path/"review.json").read_bytes())
    trials=0
    for tag,rows in pred.items():
        right=wrong=falsified=0
        for c,(p,_,_) in zip(cases,rows,strict=True):
            if not p:continue
            trials+=1
            y=interpret(c["s"],p)
            if y==c["gold"]:
                right+=1
                if any(interpret(s,p)!=expected for s,expected in probes(c)):
                    falsified+=1
            elif y is not None:wrong+=1
        r=review["arms"][tag]
        check((right,wrong,falsified)==(r["correct"],r["wrong"],r.get("falsified",0)),tag)
    return dict(history=counts,reference=len(cases),proposals=trials)


def panel_answer(words,g):
    vals={}
    for t in words:
        k,n,u=t["text"].split()
        check(u=="C","unit")
        v=Fraction(n)*1000
        err=Fraction(500,10**len(n.split(".")[1]))
        vals[k]=(v,err)
    a,h=vals["A"]
    b,k=vals["B"]
    op=g[0]
    if op=="read":return int(vals[g[1].upper()][0])
    if op=="delta":return int(abs(b-a))
    if op=="max":return "A" if a-h>b+k else "B" if b-k>a+h else None
    comparisons={"joint":[(a,h,0),(b,k,25000),(b-a,h+k,9999)],
                 "warmer":[(b-a,h+k,0)],"threshold":[(a,h,15000)]}[op]
    if any(v+e<=t for v,e,t in comparisons):return False
    if all(v-e>t for v,e,t in comparisons):return True
    return None


def audit_vision(path,key):
    counts=Counter()
    windows={}
    for v in range(2):
        for j in range(8):
            for case in read(path/f"{v}-{j}",key):
                for row in case["rows"]:
                    a=row["arms"]["A"]
                    check(a["answer"]==row["gold"],"supplied")
                    r=row["arms"]["E"]
                    counts["supplied"]+=1
                    if r["status"] not in ("answered","unknown"):continue
                    if not v:
                        y=panel_answer(case["fresh"]["tokens"],row["goal"])
                    else:
                        objs=case["fresh"]["objects"]
                        ref,=[o for o in objs if o["shape"]=="sphere"]
                        _,op,col,rel,shape=row["goal"]
                        axis="x" if rel in ("left","right") else "y"
                        y=sum(o["color"]==col and (o[axis]-ref[axis])*(1 if rel in ("right","below") else -1)>0 for o in objs)
                    check(y==r["answer"],"fresh")
                    counts["replayed"]+=1
    for route in ("full","select","cache"):
        meta,rows=read(path/route,key)
        total=[0]*4
        for r in rows:
            i=next(i for i,(q,g) in enumerate(ASK) if q==r["q"])
            d=decision(r["result"],labels(*readings(r["id"]))[i])
            total=[a+int(b) for a,b in zip(total,d)]
        windows[route]=total
        if route=="select":select=[r["result"] for r in rows]
        if route=="cache":check(select==[r["result"] for r in rows],"reuse drift")
    return dict(counts=counts,windows=windows)


if __name__=="__main__":
    for stage,fn in [("l22",audit_language),("l3",audit_vision)]:
        p=BASE/stage/str(int(sys.argv[1]))
        result=fn(p,identity(stage))
        atomic(p/"audit.json",encode(result))
        print(result)
