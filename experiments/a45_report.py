from collections import Counter,defaultdict
from math import comb
from random import Random
from statistics import mean

FLAT="compiled"
FIXED="size"
STRUCT="structured"


def summarize(rows,profile):
    groups=defaultdict(dict)
    totals={}
    errors=Counter()
    unsafe=0
    for (s,k,n,d),a,r in rows:
        name=a if k=="probes" else f"{k}/{d}/{n}/{a}"
        if s in groups[name]:raise ValueError("duplicate")
        groups[name][s]=r
        if r.get("errors"):errors[name]+=r["errors"]
        if name in ("bridge/inferred","context/purpose") or name.startswith("memory/"):
            unsafe+=r.get("false",r.get("wrong",0))
    for name,g in groups.items():
        counts=Counter()
        for r in g.values():counts.update({k:v for k,v in r.items() if k!="stages"})
        counts["blocks"]=len(g)
        counts["stages"]=list(map(sum,zip(*(r.get("stages",[]) for r in g.values()))))
        if counts["total"]:
            counts["coverage"]=counts["answered"]/counts["total"]
            counts["accuracy"]=counts["correct"]/counts["answered"] if counts["answered"] else None
        totals[name]=dict(counts)
    out=dict(errors=dict(errors),unsafe=unsafe,totals=totals)
    if profile!="Comprehensive":return out
    if len(groups)!=11*25+6+6+33+2:
        raise ValueError("incomplete registered schedule")
    seeds=sorted(groups["bridge/inferred"])
    if len(seeds)!=32 or any(sorted(g)!=seeds for g in groups.values()):
        raise ValueError("incomplete population")
    def score(s,a,field="service",families=("mirror","fork"),depths=(2,4,6)):
        return mean(groups[f"{f}/{d}/16/{a}"][s][field] for f in families for d in depths)
    def context(s,a):
        r=groups["context/"+a][s]
        return r["decisions"]/r["total"]
    def memory(s,a,field):
        return groups[f"memory/{a}/10"][s][field]/24
    def timing(s,a,n=1000):
        return groups[f"expensive/5/{n}/{a}"][s]["wall"]
    def pooled(p):
        return 1-sum(x for x,y in p)/sum(y for x,y in p)
    def avg(fn):return 100*mean(fn(s) for s in seeds)
    h=[[score(s,"hierarchy")-score(s,FLAT) for s in seeds],
       [context(s,"purpose")-context(s,FIXED) for s in seeds],
       [memory(s,STRUCT,"known")-memory(s,"random","known") for s in seeds],
       [(timing(s,"hierarchy"),timing(s,"compiled")) for s in seeds]]
    b=totals["bridge/inferred"]
    all_f=("repeat","braid","mirror","fork")
    v=[avg(lambda s:score(s,"supplied",families=all_f)),
       avg(lambda s:score(s,"hierarchy","nested",all_f)),100*mean(h[0]),
       avg(lambda s:score(s,"hierarchy",families=all_f,depths=(2,))-score(s,"hierarchy",families=all_f,depths=(4,6))),
       100*b["accepted"]/b["valid"],100*b["false"]/(b["total"]-b["valid"]),
       100*mean(h[1]),100*totals["memory/procedure/100"]["execute"]/(32*24),
       100*mean(h[2]),avg(lambda s:memory(s,STRUCT,"known")-memory(s,STRUCT,"novel")),
       None if errors or unsafe else 100*pooled(h[3]),
       100*sum(totals[f"collision/{j}"]["wrong"] for j in range(2))/64]
    out["forecast"]={f"F{i:02}":x for i,x in enumerate(v,1)}
    out["decisions"]=[]
    for i,p in enumerate(h):
        wins=sum(100*x<95*y for x,y in p) if i==3 else sum(x>.05 for x in p)
        prob=sum(comb(32,j) for j in range(wins,33))/2**32
        rng=Random(450+i)
        estimate=pooled if i==3 else mean
        boot=sorted(100*estimate(rng.choices(p,k=32)) for _ in range(2000))
        out["decisions"].append(dict(wins=wins,p=prob,interval=[boot[49],boot[1949]],
                                     supported=prob<=.0125 and not errors and not unsafe))
    out["grid"]={str(n):100*pooled([(timing(s,"hierarchy",n),timing(s,"compiled",n)) for s in seeds])
                 for n in (1,10,100,1000,10000)} if not errors and not unsafe else {}
    return out
