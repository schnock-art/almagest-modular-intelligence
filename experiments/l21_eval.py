"""Scoring isolated from training. No evaluator information enters translation."""
from copy import deepcopy
from time import perf_counter_ns as now
from collections import Counter
import re
from l21_semantics import compile_chain,canonical,execute
from l_graph import graph
from m314_store import digest,encode


def sort(p):
    op=p[-1][0]
    return "integer" if op=="count" else op[6:] if op.startswith("query_") else "truth"


def worlds(c):
    for k in ("left","front","color"):
        s=deepcopy(c["s"])
        if k=="color":
            for o in s["objects"]:
                o["color"]="yellow" if o["color"]=="gray" else "gray"
        else:
            r=s["relationships"]
            other={"left":"right","front":"behind"}[k]
            r[k],r[other]=r[other],r[k]
        try:
            y=graph(c["p"],s,sort(c["p"]))
        except ValueError:
            continue
        yield s,y


def ceiling(p):
    if p[-1][0] not in ("count","exist","query_color","query_size","query_material","query_shape"):
        return False
    if any(refs!=[i] for i,(_,refs,_) in enumerate(p[1:])):
        return False
    ops=[x[0] for x in p]
    return all(o=="unique" or o=="relate" or o.startswith("filter_") for o in ops[1:-1]) and ops.count("relate")<=3


def complexity(c):
    p=c["p"]
    depths=[]
    for op,a,b in p:
        depths.append(1+max([depths[i] for i in a],default=0))
    ops=[o for o,a,b in p]
    return [len(c["q"].split()),len(c["s"]["objects"]),ops.count("relate"),
            sum(o.startswith("filter_") for o in ops),depths[-1],max(len(a) for o,a,b in p),
            ops.count("unique"),len(p),len(encode(p))]


def failure(p,pred):
    if not ceiling(p):
        return "representation"
    if p[-1][0]!=pred[-1][0]:
        return "goal"
    if [r for o,_,r in p if o=="relate"]!=[r for o,_,r in pred if o=="relate"]:
        return "relation"
    return "attributes_or_binding"


def one(c,translate,diagnose=False):
    start=now()
    chain=None
    conf=0.
    pred=[]
    y=None
    try:
        chain,conf=translate(c["q"])
        mid=now()
        pred=compile_chain(chain)
        required={k for attrs in chain[1] for k in attrs}
        if chain[0] not in ("count","exist"):
            required.add(chain[0])
        if any(not required.issubset(o) for o in c["s"]["objects"]):
            raise ValueError("missing_evidence")
        y=graph(pred,c["s"],chain_sort(chain))
        reason="issued"
    except ValueError as e:
        reason=str(e)
        if chain is None:
            mid=now()
    end=now()
    correct=y==c["gold"]
    faithful=correct and canonical(pred)==canonical(c["p"])
    tested=changed=0
    if correct and not faithful and diagnose:
        for s,gold in worlds(c):
            tested+=1
            try:
                changed+=execute(chain,s)!=gold
            except ValueError:
                changed+=1
    if reason=="issued" and not faithful:
        reason=failure(c["p"],pred)
    return [int(faithful),int(correct),int(y is not None),mid-start,end-start,reason,conf,tested,int(changed>0)]


def chain_sort(chain):
    from l21_semantics import SORT
    if chain[0] not in SORT:
        raise ValueError("goal")
    return SORT[chain[0]]


def alternatives(rows):
    results={}
    for k in (1,2,4,"diverse","all"):
        coverage=wrong=clarify=resolved=accepted=0
        start=now()
        for c in rows:
            # deterministic scene order vs spread over observable x coordinate
            ids=list(range(len(c["values"])))
            if k=="diverse":
                order=sorted(ids,key=lambda j:c["s"]["objects"][j]["x"])
                ids=[order[j] for j in dict.fromkeys([0,len(ids)-1,len(ids)//3,2*len(ids)//3])]
            elif k!="all":
                ids=ids[:k]
            coverage+=c["hidden"] in ids
            outcomes={c["values"][i] for i in ids}
            if len(outcomes)>1:
                clarify+=1
                resolved+=c["hidden"] in ids
            else:
                accepted+=1
                wrong+=c["values"][c["hidden"]] not in outcomes
        results[str(k)]=[coverage,wrong,clarify,resolved,accepted,now()-start]
    return results
