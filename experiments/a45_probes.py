"""Finite probes. Candidate functions receive observations and current purpose only."""
import random
import zlib
from time import perf_counter_ns as clock
from analog import Scene, mapping


def reachable(edges,start,goal):
    seen={start}
    for _ in range(9):
        seen.update([v for u,v in edges if u in seen])
    return goal in seen


def infer(source,target,goal,guards,arm,witness=None):
    edges=target.edges(2)
    degree=sum(i==target.root for i,j in edges)
    if arm=="degree":
        return degree==2
    if arm=="type":
        return guards[0]
    if arm=="supplied":
        maps=[witness]
    elif arm=="direct":
        maps=[]
    else:
        maps,_,exhausted=mapping(source,target,"spread")
        if exhausted:
            return None
        if arm=="analog":
            return bool(maps)
    if not all(guards):
        return False
    if arm=="direct":
        return reachable(edges,target.root,goal) and any(
            not reachable(edges-{e},target.root,goal) for e in edges)
    for pairs in maps:
        m=dict(pairs)
        if m.get(4)!=goal or 3 not in m:
            continue
        edge=(m[3],goal)
        if edge in edges and reachable(edges,target.root,goal) and not reachable(edges-{edge},target.root,goal):
            return True
    return False


def bridges(s):
    rng=random.Random(s)
    src=Scene(0,(0,)*5,((0,1,2),(0,2,2),(1,3,2),(2,3,2),(3,4,2)),limit=2)
    for domain in ("garden","adapter","dependency"):
        for fault in ("valid","reverse","capacity","alternate","type","loss","purpose","permission","partial","distractor"):
            perm=rng.sample(range(6),6)
            edges=list(src.arcs)
            if fault=="reverse":edges[-1]=(4,3,2)
            if fault=="capacity":edges[-1]=(3,4,1)
            if fault=="alternate":edges.append((1,4,2))
            if fault=="partial":edges.pop()
            if fault=="distractor":edges.append((2,5,2))
            rng.shuffle(edges)
            # Dependency records point from consumer to prerequisite.
            reverse=domain=="dependency"
            if reverse:edges=[(v,u,w) for u,v,w in edges]
            if domain=="garden":
                # Distances in centimetres, clearance threshold in metres.
                edges=[(u,v,min(3,(100*w+rng.randrange(100))//100)) for u,v,w in edges]
            target=Scene(perm[0],(0,)*6,tuple((perm[u],perm[v],w) for u,v,w in edges),reverse=reverse,limit=2)
            guards=[fault!=x for x in ("type","loss","purpose","permission")]
            yield domain,fault,src,target,perm[4],guards,list(enumerate(perm))


def view(obs,purpose,arm):
    x,y,permission,exception=obs
    if not permission:
        return None
    if arm=="purpose":
        # Start with size alone. Look for a counterexample before reading y.
        def eval_at(z):
            if purpose=="size":return x
            if purpose=="balance":return abs(x-z)
            grade=min(100,x+z)
            if purpose=="grade":return grade
            return int(grade>=60 and not exception)
        first=eval_at(0)
        for z in range(1,61):
            if eval_at(z)!=first:
                return None if y is None else eval_at(y)
        return first
    if y is None:
        if purpose=="size" and arm in ("direct","size"):return x
        return None
    grade=min(100,x+y)
    alternatives={"size":x,"balance":abs(x-y),"grade":grade,
                  "eligible":int(grade>=60 and not exception)}
    return alternatives[purpose if arm=="direct" else arm]


def histories(s):
    rng=random.Random(s)
    values=[rng.randrange(1,180) for _ in range(250)]
    return [bytes(v for i,x in enumerate(values) for v in (x,180-x,i,(i*17+s)%256))
            for values in (values,[181-x if i==249 else x for i,x in enumerate(values)])]


def retain(raw,arm,pct,s):
    if arm=="full":return raw
    if arm=="lossless":return zlib.compress(raw)
    if arm=="procedure":return bytes([sum(raw[:2])])
    ids=list(range(250))
    if arm=="random":random.Random(s+19).shuffle(ids)
    if arm=="boundary":ids.sort(key=lambda i:abs(raw[4*i]-90),reverse=True)
    if arm=="structured":ids.sort(key=lambda i:i%8)
    if arm=="provenance":ids.reverse()
    count=(10*pct-1)//2
    field=3 if arm=="provenance" else 0
    return bytes([field])+bytes(v for i in ids[:count] for v in (i,raw[4*i+field]))


def answer(blob,arm,purpose,i):
    if purpose=="execute":return ((blob[0] if arm=="procedure" else 180)+i)%181
    field=3 if purpose=="origin" else 0
    if arm in ("full","lossless"):
        raw=zlib.decompress(blob) if arm=="lossless" else blob
        x=raw[i*4+field]
    else:
        if blob[0]!=field:return None
        x=dict(zip(blob[1::2],blob[2::2])).get(i)
        if x is None:return None
    return x if purpose in ("origin","known","declared") else 360-x


def probes(s):
    result={}
    def timed(name,fn):
        start=clock()
        out=fn()
        result[name]=dict(values=out,ns=clock()-start)
    cases=list(bridges(s))
    for a in ("degree","type","analog","direct","supplied","inferred"):
        timed("bridge/"+a,lambda:[infer(src,t,g,h,a,w if a=="supplied" else None)
                                  for _,_,src,t,g,h,w in cases])
    for a in ("size","balance","grade","eligible","purpose","direct"):
        timed("context/"+a,lambda:[view(obs,p,a) for obs,p in contexts(s)])
    for raw in histories(s)[:1]:
        for a in ("full","lossless","procedure","random","structured","boundary","provenance","prefix"):
            for pct in ([100] if a in ("full","lossless","procedure") else [1,5,10,25,50,100]):
                start=clock()
                blob=retain(raw,a,pct,s)
                cost=clock()-start
                key=f"memory/{a}/{pct}"
                timed(key,lambda:[answer(blob,a,p,i) for p,i in questions(s)])
                result[key].update(size=len(blob),select=cost,blob=blob.hex())
    for j,raw in enumerate(histories(s)):
        blob=retain(raw,"structured",10,s)
        timed(f"collision/{j}",lambda:[answer(blob,"structured","discarded",249)])
    return result


def contexts(s):
    for i in range(12):
        x=(s+7*i)%60
        for y,grant,exc in [(x,True,False),(60-x,True,False),(60-x,True,True),(None,True,False),(x,False,False)]:
            for p in ("size","balance","grade","eligible"):
                yield (x,y,grant,exc),p


def questions(s):
    for i in range(24):
        yield "execute",i
        yield "declared",0
        yield "known",8*((s+i)%31)
        yield "novel",8*((s+i)%31)+1
        yield "origin",i
    yield "discarded",249
