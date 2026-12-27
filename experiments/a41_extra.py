"""A4.1 supplementary hierarchy, numerical acquisition and external controls."""
import random
from itertools import product
from time import perf_counter_ns as clock
import numpy as np

from a41_core import rank,DOMAIN,bit,compatible,investigate,permits,restrict
from a4_tasks import wire,episode
from m314_store import digest,encode


def hierarchy(seed,table,rules,call):
    rng=random.Random(seed)
    source=rng.sample([j for j,m in enumerate(table) if 0<m<8191],6)
    start=clock()
    components=[]
    for j in source:
        rows=[episode("e"+str(t),DOMAIN[i],bool(bit(table[j],i)),t>=13)
              for t,i in enumerate(list(range(13))+list(range(6)))]
        fit=call("fit",[rows,False])["record"]
        if fit["status"]!="validated" or len(fit["surviving"])!=1:
            raise ValueError("component")
        components.append(fit["surviving"][0])
    build=clock()-start
    # General-purpose join language. Both slots can use any learned component.
    points=sorted({rank(p) for p in product(range(4),repeat=4)})
    rng.shuffle(points)
    projections=[(0,1,2),(1,2,3)]
    def project(v,j):
        return DOMAIN.index(rank([v[k] for k in projections[j]]))
    def apply(j,k,e,v):
        a,b=bit(table[j],project(v,0)),bit(table[k],project(v,1))
        return a|b if e else a&b
    a,b=rng.sample(source,2)
    either=rng.randrange(2)
    truth=[apply(a,b,either,v) for v in points]
    start=clock()
    columns=[[DOMAIN.index(rank([v[k] for k in p])) for v in points] for p in projections]
    masks=[[sum(bit(m,i)<<t for t,i in enumerate(side)) for m in table] for side in columns]
    setup=clock()-start
    label=sum(y<<i for i,y in enumerate(truth[:48]))
    train=(1<<48)-1
    def solve(bank):
        start=clock()
        survivors={}
        for j,k in product(bank,repeat=2):
            u,v=masks[0][j],masks[1][k]
            for op,y in enumerate([u&v,u|v]):
                if y&train==label:
                    survivors.setdefault(y,(j,k,op))
        ns=clock()-start
        first=next(iter(survivors.values()))
        score=sum(apply(*first,x)==t for x,t in zip(points[48:],truth[48:],strict=True))
        return dict(ns=ns,classes=len(survivors),score=score,chosen=first)
    arms={k:solve(components if k=="reuse" else range(len(table))) for k in rng.sample(["flat","reuse"],2)}
    chosen=arms["reuse"]["chosen"]
    # Execute the selected lower-level components on new bindings, independently of table scoring.
    validation=clock()
    values=[]
    for j,p in zip(chosen[:2],projections,strict=True):
        inputs=[wire([v[k] for k in p],"test"+str(i)) for i,v in enumerate(points[48:])]
        values.append([int(r["Ok"]) for r in call("execute",[rules[j],inputs])[1]])
    answers=[(u|v if chosen[2] else u&v) for u,v in zip(*values,strict=True)]
    if sum(u==v for u,v in zip(answers,truth[48:],strict=True))!=arms["reuse"]["score"]:
        raise ValueError("composition")
    elapsed=clock()-validation
    # Withdraw the selected first child. Search again in the remaining bank.
    repair=clock()
    remaining=[j for j in components if j!=chosen[0]]
    recovered=any(all(apply(j,k,e,x)==y for x,y in zip(points[:48],truth[:48],strict=True))
                  for j,k,e in product(remaining,remaining,range(2)))
    return dict(arms=arms,target=[a,b,either],components=components,points=points,build=build,
                setup=setup,validation=elapsed,recovered=recovered,repair=clock()-repair)


def numerical(i,n):
    # Reconstruct a latent three-channel measurement under a known linear mixing operator.
    indices=np.arange(n,dtype=float)
    a=np.cos(np.add.outer(indices,indices)/n)+np.eye(n)*2*n
    latent=indices.copy()
    latent[:3]=DOMAIN[i]
    sensor=a@latent
    values=np.linalg.solve(a,sensor)
    if np.max(np.abs(a@values-sensor))>1e-7:
        raise ValueError("residual")
    return DOMAIN.index(rank(np.rint(values[:3]).astype(int).tolist()))


def service(seed,table,prices):
    rng=random.Random(seed+37)
    target=rng.randrange(len(table))
    order=rng.sample(range(13),13)
    initial=[[i,bit(table[target],i)] for i in order[:2]]
    goal=order[2]
    sizes=[rng.choice([4,4,72]) for _ in DOMAIN]
    costs=[prices[str(n)] for n in sizes]
    result={}
    for regime in ["full","restricted","low","noise"]:
        available=order if regime!="restricted" else order[3:8]
        demand=1 if regime=="low" else 8
        arms={}
        def buy(i):
            seen=numerical(i,sizes[i])
            return bit(table[target],seen)^int(regime=="noise" and i%4==1)
        for p in rng.sample(["counter","goal","price","voi","independent"],5):
            start=clock()
            path=None
            if p!="independent":
                path=investigate(table,initial,available,"counter" if p=="goal" else p,buy,costs,limit=6,
                                 goal=None if p=="counter" else goal,value=demand*costs[goal])
            votes=set() if not path else {bit(table[j],goal) for j in path["ids"]}
            fallback=len(votes)!=1
            if fallback:
                # Independent trusted service for each request, no retention.
                answers=[bit(table[target],numerical(goal,sizes[goal])) for _ in range(demand)]
            else:
                answers=[next(iter(votes))]*demand
            ns=clock()-start
            arms[p]=dict(ns=ns,fallback=fallback,wrong=answers[0]!=bit(table[target],goal),trace=path)
        result[regime]=arms
    return dict(target=target,goal=goal,sizes=sizes,regimes=result)


def external(call):
    from b1 import groups,registry,choose,prepare
    prepare("clevr")
    g=groups("clevr","val")
    excluded=set()
    for tier in ("regression","milestone"):
        excluded.update(choose("clevr",tier,registry("clevr"),g,set())[0])
    for key,n in [(98410,192),("a4",256)]:
        excluded.update(sorted(g.keys()-excluded,key=lambda k:digest(encode(["clevr",key,k] if key==98410 else [key,k])))[:n])
    keys=sorted(g.keys()-excluded,key=lambda k:digest(encode(["a41",k])))[:320]
    if len(excluded)!=736 or len(keys)!=320:
        raise ValueError("panel")
    # Equality omitted initially. Seek a discriminating scene without seeing its label.
    xs=[]
    for key in keys:
        objects=g[key][0][0]["objects"]
        xs.append([sum(o["shape"]==s for o in objects) for s in ("cube","sphere","cylinder")])
    initial=[i for i,v in enumerate(xs[:64]) if v[0]!=v[1]]
    def observed(i,check):
        a,b,c=xs[i]
        return episode("scene"+str(i),xs[i],a<=b,check)
    rows=[observed(i,j>=len(initial)-10) for j,i in enumerate(initial)]
    tests=[wire(x,"case"+str(i)) for i,x in enumerate(xs[128:])]
    def fit(data):
        r=call("fit",[data,False])["record"]
        answers=call("execute",[r["candidate"],tests])[1]
        return dict(status=r["status"],remaining=len(r["surviving"]),
                    right=sum(v["Ok"]==(b-a>=0) for v,(a,b,c) in zip(answers,xs[128:],strict=True)))
    first=fit(rows)
    probe=next(i for i in range(64,96) if xs[i][0]==xs[i][1])
    # This is a manually supplied boundary strategy.
    last=fit(rows+[observed(probe,False)]+[observed(i,True) for i in range(96,128)])
    return dict(manifest=digest(encode(keys)),train=len(rows),initial=first,updated=last,
                ties=sum(a==b for a,b,c in xs[128:]),total=len(tests))
