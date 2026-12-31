"""Frozen reductions. Forecast ledger only for the complete protected schedule."""
from collections import Counter,defaultdict
from math import comb
from random import Random
from r51_check import EVENTS

WINNER="selective"  # development lock


def pct(a,b):
    return 100*a/b if b else None


def saving(pairs):
    denominator=sum(y for x,y in pairs)
    return 100*(1-sum(x for x,y in pairs)/denominator) if denominator else None


def summarize(rows,profile):
    groups=defaultdict(dict)
    errors=Counter()
    unsafe=0
    totals={}
    for (seed,k,n,c,b),a,r in rows:
        group=groups[k,n,c,b,a]
        if seed in group:
            raise ValueError("duplicate arm")
        group[seed]=r
        if r["errors"]:
            errors[a]+=r["errors"]
        if a!="blind":
            unsafe+=r.get("illegal",0)
    for key,g in groups.items():
        out=Counter()
        for r in g.values():
            out.update({k:v for k,v in r.items() if k!="stages"})
        out["blocks"]=len(g)
        out["stages"]=list(map(sum,zip(*(r.get("stages",[]) for r in g.values()))))
        out["peak"]=max(r.get("peak_bytes",0) for r in g.values())
        out["archive_pct"]=pct(out["archive"],out["read"]/24)
        out["restored_pct"]=pct(out["archive"]+out["cool"],out["acquire"]+out["archive"]+out["cool"])
        totals["/".join(map(str,key))]=dict(out)

    def panel(k,a,n):
        g=groups.get((k,n,4,16,a),{})
        return g if profile!="Comprehensive" or len(g)==32 else {}

    def contrast(k,a,b,n=1000,metric="wall"):
        l,r=panel(k,a,n),panel(k,b,n)
        if not l or l.keys()!=r.keys():
            return []
        p=[]
        for s,x in sorted(l.items()):
            y=r[s]
            if any(z["errors"] or z.get("illegal") for z in (x,y)):
                return []
            if b!="all" and x.get("allocated")!=y.get("allocated"):
                return []
            p.append((x[metric],y[metric]))
        return p

    grid={}
    for k,a,b in [("shift","valid","cost"),("season","fixed","lru"),
                  ("cheap","fixed","lru"),("hetero","adaptive",WINNER)]:
        grid[k]={str(n):saving(contrast(k,a,b,n)) for n in [1,10,100,1000,10000]}
    out=dict(errors=dict(errors),unsafe=unsafe,totals=totals,grid=grid,comparator=WINNER,
             first_positive={k:next((n for n,v in line.items() if v is not None and v>0),None)
                             for k,line in grid.items()})
    if profile!="Comprehensive":
        return out
    h=[contrast("shift","valid","cost"),contrast("season","fixed","lru"),
       contrast("restore","selective","full",1,"sparse"),contrast("hetero","adaptive",WINNER)]
    rs=panel("restore","selective",1)
    x=panel("experience","inaccessible",64)
    y=panel("experience","archived",64)
    values=[saving(h[0]),saving(contrast("shift","valid","cost",metric="obsolete_ns_bytes")),
            saving(contrast("shift","valid","lru")),saving(h[1]),
            saving(contrast("cheap","fixed","lru")),
            saving(contrast("season","fixed","all",metric="avg_bytes")),
            pct(sum(r["good"] for r in rs.values()),8*len(rs)),
            pct(sum(r["illegal"] for r in rs.values()),(len(EVENTS)-1)*len(rs)),saving(h[2]),saving(h[3]),
            pct(sum(r["correct"] for r in x.values()),64*len(x)),
            pct(sum(y[s]["revised"]-x[s]["revised"] for s in x),len(x)) if x.keys()==y.keys() else None]
    out["forecast"]={f"F{i:02}":v for i,v in enumerate(values,1)}
    decisions=[]
    for i,p in enumerate(h):
        wins=sum(100*x<(90 if i==2 else 95)*y for x,y in p)
        prob=sum(comb(len(p),j) for j in range(wins,len(p)+1))/2**len(p)
        rng=Random(510+i)
        boot=sorted(saving(rng.choices(p,k=len(p))) for _ in range(2000)) if p else []
        decisions.append(dict(blocks=len(p),wins=wins,p=prob,saving=saving(p),
                              interval=[boot[49],boot[1949]] if boot else None,
                              supported=len(p)==32 and prob<=.0125 and not unsafe and not(set(errors)-{"blind"})))
    out["decisions"]=decisions
    return out
