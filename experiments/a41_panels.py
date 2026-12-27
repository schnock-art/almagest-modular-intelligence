"""Private generators. Policies see only offered features, labels bought and declared provenance."""
import random
from time import perf_counter_ns as clock
from itertools import combinations

from a41_core import DOMAIN,bit,compatible,decide,evidence,investigate,permits,restrict,retain

POLICIES="passive random stratified rotate diverse confirm boundary pool counter".split()
RETENTION="random representative support contradiction boundary rare strategic".split()
ORIGINS="independent duplicate near shared sensor event derived prediction replay multipath narrow invisible quantized".split()
VISIBILITY="explicit partial absent false".split()


def active(seed,table):
    rng=random.Random(seed)
    data=[]
    for target in rng.sample(range(len(table)),8):
        perm=rng.sample(range(13),13)
        initial=[[i,bit(table[target],i)] for i in perm[:2]]
        offers=perm[2:]
        biased=sorted(offers,key=lambda i:len(set(DOMAIN[i])),reverse=True)
        strata=sorted(offers,key=lambda i:(sum(1 for j in offers[:offers.index(i)] if len(set(DOMAIN[j]))==len(set(DOMAIN[i]))),i))
        paths={}
        for p in rng.sample(POLICIES,len(POLICIES)):
            order=dict(passive=biased,stratified=strata,rotate=sorted(offers)).get(p,offers)
            paths[p]=investigate(table,initial,order,p,lambda j:bit(table[target],j),[1]*13)
        data.append(dict(target=target,paths=paths))
    return data


def boundaries(seed):
    rng=random.Random(seed)
    data=[]
    for regime in ["dense","sparse","reversed","exception","hidden"]:
        cut=rng.randrange(-5,6)
        sign=-1 if regime=="reversed" else 1
        channel=rng.randrange(3)
        def item(z):
            v=[rng.randint(-20,20) for _ in range(3)]
            v[channel]=sign*(z+cut)
            if regime=="exception":
                ok=abs(z)<=7
            elif regime=="hidden":
                ok=rng.random()<.7
            else:
                ok=z<=0
            return [v,ok,z]
        grid=[j for j in range(-13,14) if regime!="sparse" or abs(j)>=5]
        rows=[item(z) for z in rng.sample(grid,min(20,len(grid)))]
        start=clock()
        cuts=restrict([(x,y) for x,y,_ in rows])
        ns=clock()-start
        tests=[item(z) for z in range(-21,22)]
        # The original rule predicts eligibility. Where inapplicable its answer flips.
        result=[]
        for v,ok,z in tests:
            inside=permits(cuts,v)
            result.append([v,ok,z,inside])
        data.append(dict(regime=regime,rows=rows,cuts=cuts,tests=result,ns=ns))
    return data


def quality(seed,table):
    rng=random.Random(seed)
    output={}
    target=next(m for m in table if all(bit(m,i)==(v[0]<=v[1]) for i,v in enumerate(DOMAIN)))
    broad=rng.sample(range(13),13)
    limited=[i for i in broad if DOMAIN[i][0]!=DOMAIN[i][1]]
    for kind in ORIGINS:
        data=[]
        for j in range(26):
            i=broad[j%13]
            root=j
            origin="observation"
            signal=rng.randrange(1000)*4
            y=bit(target,i)
            if kind in ("duplicate","event","near","replay","multipath"):
                i=limited[j%3]
                root=j%3
                signal=root*4+(j//3%4 if kind=="near" else 0)
                y=bit(target,i)
            if kind in ("derived","prediction","replay","multipath") and j>=2:
                origin=kind
            if kind in ("shared","sensor","invisible"):
                root=j%3
            if kind=="sensor":
                y=bit(target,i)^(DOMAIN[i][0]==DOMAIN[i][1])
                signal=root*4
            if kind=="quantized":
                signal=(j%3)*4
            if kind=="narrow":
                i=limited[j%len(limited)]
                y=bit(target,i)
            if kind=="prediction":
                y=int(DOMAIN[i][0]<DOMAIN[i][1])
            if kind=="invisible":
                i,y,_,_,signal=output["independent"]["raw"][j]
            data.append([i,y,root,origin,signal])
        cases={}
        for mode in VISIBILITY:
            revealed=[]
            for j,(i,y,r,o,s) in enumerate(data):
                if mode=="partial" and j%2 or mode=="absent":
                    r=None
                if mode=="false":
                    r=j
                # Machine-recorded origin remains available even if source identifiers fail.
                revealed.append((i,y,r,o,s))
            t=clock()
            result=evidence(revealed,table)
            result["ns"]=clock()-t
            cases[mode]=result
        ids=compatible(table,[(i,y) for i,y,*_ in data])
        output[kind]=dict(raw=data,cases=cases,count=ids[0] if ids else None)
    return dict(target=target,groups=output)


def absence(seed,table):
    rng=random.Random(seed)
    out={}
    for name in ["inside","sum","depth","piecewise","local","missing_input","noise","restricted","unseen"]:
        rows=[]
        for t in range(3):
            for i in rng.sample(range(13),13):
                a,b,c=[x+t for x in DOMAIN[i]]
                y=a<b
                if name=="sum":
                    y=a+b<c
                if name=="depth":
                    y=(a<=b<=c or c<=b<=a)
                if name=="piecewise":
                    y=(a<b if c<2 else a>=b)
                if name=="local":
                    y=(a<b)^(a==b==c==2)
                if name=="missing_input":
                    y=(a<b)^(t==2)
                if name=="noise" and t==2 and i==5:
                    y=not y
                if name=="restricted" and a==b:
                    continue
                # unseen equals strict on the sensor domain, changes only at a>10.
                if name=="unseen":
                    y=(a<b)^(a>10)
                rows.append([i,int(y),len(rows),"observation",len(rows)*4])
        out[name]=dict(evidence(rows,table),rows=rows)
    return out


def retention(seed,table):
    rng=random.Random(seed)
    options=[(a,b) for a,b in combinations(table,2) if 1<=(a^b).bit_count()<=3]
    old,true=rng.choice(options)
    if rng.random()<.5:
        old,true=true,old
    agree=[i for i in range(13) if bit(old,i)==bit(true,i)]
    # A regime shift followed by a narrow future stream that misses some changed ranks.
    archive=list(range(13))+rng.choices(agree,k=26)
    rng.shuffle(archive)
    future=rng.sample(agree,7)
    results={}
    for noise in [False,True]:
        rows=[(i,bit(true,i)) for i in archive]
        if noise:
            j=rng.randrange(len(rows))
            rows[j]=(rows[j][0],1-rows[j][1])
        arms={}
        for p in RETENTION:
            start=clock()
            kept=retain(rows,p,6,old)
            ids=compatible(table,kept+[(i,bit(true,i)) for i in future])
            arms[p]=dict(kept=kept,ids=ids,ns=clock()-start)
        results["noisy" if noise else "clean"]=dict(records=rows,arms=arms)
    return dict(old=old,target=true,future=future,results=results)


def histories(seed,table,execute):
    rng=random.Random(seed)
    target=next(j for j,m in enumerate(table) if all(bit(m,i)==(a<=b) for i,(a,b,c) in enumerate(DOMAIN)))
    order=rng.sample(range(13),13)
    restricted=[i for i in order if DOMAIN[i][0]!=DOMAIN[i][1]]
    out={}
    for label,initial in [("restricted",restricted[:6]),("balanced",order[:6]),("tiny",order[:2])]:
        rows=[[i,bit(table[target],i)] for i in initial]
        def solve(p,pop="all",reverse=False):
            return investigate(table,rows,order,p,lambda i:bit(table[target],i),[1]*13,limit=4,
                               population=pop,reverse=reverse)
        out[label]={p:solve(p) for p in ["confirm","diverse","mixed","counter","random"]}
        out[label]["passive"]=investigate(table,rows,sorted(order,key=lambda i:-len(set(DOMAIN[i]))),
            "passive",lambda i:bit(table[target],i),[1]*13,limit=4)
        for pop in ["1","4","diverse"]:
            out[label]["keep"+pop]=solve("counter",pop)
        out[label]["reverse"]=solve("confirm",reverse=True)
        out[label]["clone"]=solve("confirm")
        # A smaller live replicate acquires each requested label through A1.
        for policy in ("counter","confirm"):
            out[label]["live_"+policy]=investigate(table,rows,order,policy,lambda i:execute(target,i),[1]*13,limit=4)
        # Inject the same future contradiction opportunities after early stopping.
        future=sorted(order,key=lambda i:DOMAIN[i][0]!=DOMAIN[i][1])
        for path in out[label].values():
            ids=path["ids"].copy()
            for i in future:
                ids=[j for j in ids if bit(table[j],i)==bit(table[target],i)]
            path["after_forced"]=ids
    return dict(target=target,groups=out)
