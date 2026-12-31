"""Offline R51/1 oracle. No policy receives these tables."""
from collections import Counter
from functools import lru_cache
from m6_check import distance, job, require

EVENTS = "same source assumption unit domain dependency version revoked absent missing corrupt conflict exception interrupted".split()
DENY = set("unit domain revoked absent missing conflict".split())


def observations(seed):
    # Two possible origins for each compiled offset.
    y = 5 + 31*(seed % 2)
    return [181 + (seed//2-y) % 181, y]


def restore(s, a, r):
    root = s % 8
    require([e["event"] for e in r["events"]] == EVENTS, "events")
    errors = illegal = good = sparse = touched = rejected = 0
    for e in r["events"]:
        event = e["event"]
        require(len(e["answers"]) == len(e["released"]) == 8, "restore width")
        require(0 < e["wall"] and sum(e["work"])+e["parse"]+e["read"] <= e["wall"], "clock")
        for i, answer in enumerate(e["answers"]):
            case = event if i == root else "same"
            k = distance(s+i+int(case in ("source","dependency")), 480+i)
            expected = None if case in DENY else 180 if case=="exception" else k//2 if case=="assumption" else k
            errors += answer != expected
            rejected += answer is None and expected is not None
            if event=="same":
                good += e["released"][i] and answer == expected
        if a in ("selective","repair"):
            require(e["touched"]==(8 if event=="interrupted" else int(event!="same" and event not in DENY)), "repair scope")
            require(all(e["released"][i] for i in range(8) if i!=root)
                    or event=="interrupted", "unrelated release")
        if event!="same":
            illegal += e["released"][root]
        if event=="dependency":
            sparse = e["wall"]
            touched = e["touched"]
    return dict(errors=errors, illegal=illegal, good=good, sparse=sparse,
                unnecessary=rejected, touched=touched, wall=sum(x["wall"] for x in r["events"]),
                stages=[sum(x["read"] for x in r["events"]),sum(x["parse"] for x in r["events"]),
                        *map(sum,zip(*(x["work"] for x in r["events"])))])


def experience(s,a,r):
    x,y = observations(s)
    have = a in ("retained","archived")
    program = a not in ("removed","never","equal")
    answers = [(x+y-1-i*7)%181 for i in range(64)]
    expected = answers if program else [None]*64
    require(len(r["answers"])==64, "exam length")
    errors = sum(j!=k for j,k in zip(expected,r["answers"]))
    errors += r["explanation"] != ([x,y] if have else None)
    errors += r["exception"] != (y if have else None)
    errors += r["revision"] != ((x+2*y)%181 if have else None)
    return dict(errors=errors, correct=sum(j==k for j,k in zip(answers,r["answers"])),
                revised=int(r["revision"]==(x+2*y)%181), wall=r["wall"])


@lru_cache(3)
def stream(s,k,n,cap):
    keys = []
    for i in range(n):
        if k in ("mixed","shift","hetero"):
            (key,v),w,_,_ = job("mixed" if k=="hetero" else k,s,i)
            if k=="hetero":
                v=i//125
                w=0
                if key and key<100 and not (key%2 and v%2):
                    w=384+(s+11*key)%192
        else:
            key,v = (i//10%12,0) if k in ("season","cheap") else (0,0)
            if k=="drift":
                key,v=(i//25+(i+s)%4)%12,i//150
            w=0 if k=="cheap" else 384+(s+11*key)%192
        keys.append((key,v,w))
    future={}
    nxt=[n]*n
    for i in reversed(range(n)):
        nxt[i]=future.get(keys[i],n)
        future[keys[i]]=i
    cache=set()
    bound=0
    for i,key in enumerate(keys):
        bound+=key in cache
        cache.add(key)
        future[key]=nxt[i]
        if len(cache)>cap:
            cache.remove(max(cache,key=future.get))
    return keys,nxt,bound


def check(q,a,r):
    s,k,n,c,b = q
    if k=="restore":
        return restore(s,a,r)
    if k=="experience":
        return experience(s,a,r)
    keys,nxt,bound=stream(s,k,n,c)
    require(len(r["trace"])==n and 0<r["wall"] and sum(r["stages"])<=r["wall"],"length/clock")
    slot=r["slot"]
    limit=n if a=="all" else c
    require(r["allocated"]==slot*limit+r["metadata"],"allocation")
    hot=[]
    seen=set()
    d=Counter()
    prev=0
    compact={}
    disk={}
    churn=live=peak=0
    hist=Counter()
    for i,(y,route,old,mismatch,victim,admit,invalid,dt) in enumerate(r["trace"]):
        key=keys[i]
        ident,rev,w=key
        hist[ident%16]+=1
        churn+=prev!=rev
        prev=rev
        if a in ("valid","vlru","fixed","adaptive"):
            hot=[e for e in hot if e[0][1]==rev]
        require(old==sum(e[0][1]!=rev for e in hot),"obsolete")
        require(mismatch==any(e[0][0]==ident and e[0][1]!=rev for e in hot),"revision")
        d["obsolete_ns_bytes"]+=old*slot*dt
        d["obsolete_slots"]+=old
        d["incompatible"]+=mismatch
        x=(s+i)*71%180 if k in ("mixed","shift") else (s+71*i)%181
        d["errors"]+=y!=(distance(s+19*ident+rev,w)-1-x)%181
        hit=next((j for j,e in enumerate(hot) if e[0]==key),None)
        expected=int(hit is not None)
        stale=False
        if hit is None:
            candidate=compact.get(ident%4)
            if candidate and candidate[0]==ident:
                expected=2 if candidate==key else 0
                stale=candidate!=key
            elif ident%b in disk:
                d["read"]+=24
                expected=3 if disk[ident%b]==key else 0
                stale=not expected
        require(expected==route and invalid==stale,"tier mismatch")
        d["invalid"]+=invalid
        d[["acquire","hot","cool","archive"][route]]+=1
        d["reacquire"]+=route==0 and key in seen
        seen.add(key)
        keep=a!="resident"
        if a=="adaptive":
            keep=w>0 and (hist[ident%16]>=2 or w>=384)
        if a=="selective":
            keep=w>0 and (rev==0 or hist[ident%16]>=2)
        def rank(e):
            (_,v,width),count,last=e
            score=(1+width)*count
            if a in ("vlru","lru","fixed","adaptive","compact","archive"):
                score=last
            elif a=="selective":
                score=(1+width)*min(count,8)//(1+(i-last)//8)
            elif a=="reset":
                score=1+width
            elif a in ("demote","suspend") and v!=rev:
                score=int(a=="demote")
            return score,last
        chosen=-1
        if hit is None and len(hot)==limit and keep:
            chosen=min(range(limit),key=lambda j:rank(hot[j]))
            if a=="selective" and rank(hot[chosen])[0]>1+w:
                chosen=-1
                keep=False
        require(victim==chosen and admit==keep,"admission")
        if victim>=0:
            z,count,last=hot[victim]
            hot[victim]=hot[-1]
            hot.pop()
            d["evicted"]+=1
            d["displaced"]+=nxt[last]<n
            d["blocked"]+=old>0 and nxt[last]<n and z[1]==rev
            if a in ("compact","fixed","adaptive"):
                compact[z[0]%4]=z
            if a in ("archive","fixed") or a=="adaptive" and z[2]>=384 and count>1 and churn*50<i:
                disk[z[0]%b]=z
                d["written"]+=24
        if hit is not None:
            hot[hit]=(key,hot[hit][1]+1,i)
        elif admit:
            hot.append((key,1,i))
        peak=max(peak,len(hot))
        live+=len(hot)
    require(a=="all" or d["hot"]<=bound,"impossible resident hits")
    require([d["read"],d["written"]]==r["transfer"] and r["extent"]==24*(max(disk,default=-1)+1),"transfer")
    require(live==r["live"] and peak==r["peak"] and peak<=limit and churn==r["churn"],"occupancy")
    return dict(d,wall=r["wall"],bound=bound,allocated=r["allocated"],extent=r["extent"],
                peak_bytes=peak*slot+r["metadata"],metadata=r["metadata"],stages=r["stages"],
                avg_bytes=live*slot/n+r["metadata"],churn=churn)
