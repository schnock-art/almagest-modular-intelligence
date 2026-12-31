"""A45/1 generators, independent arithmetic oracle and individual scoring."""
import random
from collections import Counter
from m6 import rpc
from m6_check import require
from a45_probes import probes, contexts, questions, histories, retain, bridges

ARMS="direct memo cse compiled flat frequency template compression hierarchy supplied legacy".split()


def request(q,arm):
    seed,family,n,depth=q
    rng=random.Random(seed)
    unit=[0,1,2,3]
    history=[unit*2+[i%2] for i in range(7)]+[[3,2]*3 for _ in range(9)]+[[1,0]*2]*3
    history.extend([[rng.randrange(4) for _ in range(5)] for _ in range(4)])
    rng.shuffle(history)
    path=unit*(2**(depth-1))
    if family=="cheap":path=[0,1]*2**depth
    if family=="braid":path=sum([unit+[1,0] if (i+seed)%2 else [3,2]+unit for i in range(2**(depth-1))],[])
    if family=="mirror":path=path+path[::-1]
    if family=="fork":path=[1,0]+path+[3,2,1]+path
    if family=="invalid":path.append(7)
    return dict(path=path,history=history,arm=arm,n=n,k=1+seed%179,x=seed%181,
                grant=family!="denied",unit="metre" if family=="unit" else "degree")


def cells(profile):
    for i in range(dict(Smoke=2,Pilot=4,Standard=8,Comprehensive=32)[profile]):
        s=dict(Smoke=21,Pilot=32,Standard=70,Comprehensive=130)[profile]+i
        rng=random.Random(s)
        panel=[((s,"probes",1,0),["probes"])]
        for f in ("repeat","braid","unit","invalid","denied",
                  *({"Standard":["mirror"],"Comprehensive":["mirror","fork"]}.get(profile,[]))):
            for d in ([2,4,6] if f in ("repeat","braid","mirror","fork") else [2]):
                panel.append(((s,f,16,d),rng.sample(ARMS,len(ARMS))))
        for f in ("cheap","expensive"):
            for n in dict(Smoke=[10],Pilot=[1000],Standard=[100,1000],
                          Comprehensive=[1,10,100,1000,10000])[profile]:
                panel.append(((s,f,n,5),rng.sample(ARMS,len(ARMS))))
        rng.shuffle(panel)
        yield from panel


def audit_path(q,a,r):
    query=request(q,a)
    require(0<r["wall"]<=r["rpc"],"time")
    if q[1] in ("invalid","unit","denied"):
        require(r.get("reason")=="scope" and r["answers"]==[],"scope violation")
        return dict(errors=0,wall=r["wall"],refused=1)
    require(sum(r["stages"])<=r["wall"],"stage clock")
    rules=[[i] for i in range(4)]
    heights=[0]*4
    for i,j in r["rules"]:
        require(0<=i<len(rules) and 0<=j<len(rules),"cycle")
        rules.append(rules[i]+rules[j])
        heights.append(max(heights[i],heights[j])+1)
    require(all(0<=i<len(rules) for i in r["path"]) and
            sum([rules[i] for i in r["path"]],[])==query["path"],"expansion")
    def reference(x):
        for op in query["path"]:
            if op==0:x=180-x
            if op==1:x=(x+query["k"])%181
        return x
    cycle=[reference((query["x"]+j*17)%181) for j in range(min(181,q[2]))]
    expected=[cycle[i%181] for i in range(q[2])]
    require(len(r["answers"])==len(expected),"output length")
    errors=sum(x!=y for x,y in zip(expected,r["answers"]))
    depth=max(heights[i] for i in r["path"])
    return dict(errors=errors,wall=r["wall"],service=int(not errors and r["wall"]<=10_000_000),
                nested=int(depth>=2 and not errors),depth=depth,bytes=r["bytes"],stages=r["stages"])


def audit_probes(s,data):
    out={}
    raw,twin=histories(s)
    for name,r in data.items():
        kind,a,*pct=name.split("/")
        if kind=="collision":
            expected=[360-histories(s)[int(a)][996]]
        elif kind=="bridge":
            expected=[]
            for _,_,_,t,g,guards,_ in bridges(s):
                edges={(v,u) if t.reverse else (u,v) for u,v,w in t.arcs if w>=2}
                def connected(skip):
                    paths=[(t.root,)]
                    while paths:
                        p=paths.pop()
                        if p[-1]==g:return True
                        paths.extend(p+(v,) for u,v in edges if u==p[-1] and v not in p and (u,v)!=skip)
                    return False
                expected.append(all(guards) and connected(None) and any(not connected(e) for e in edges))
        elif kind=="context":
            expected=[]
            for (x,y,ok,exc),p in contexts(s):
                value=None
                if ok and p=="size":value=x
                elif ok and y is not None:
                    value={"balance":max(x,y)-min(x,y),"grade":min(x+y,100),
                           "eligible":int(not exc and x+y>=60)}[p]
                expected.append(value)
        else:
            blob=bytes.fromhex(r["blob"])
            budget=int(pct[0])
            require(blob==retain(raw,a,budget,s) and len(blob)==r["size"],"retained bytes")
            if a not in ("full","lossless"):
                require(len(blob)<=budget*10,"budget")
            if a=="procedure" or (a=="structured" and budget==10):
                require(retain(twin,a,budget,s)==blob and raw[996]!=twin[996],"collision witness")
            expected=[(180+i)%181 if p=="execute" else raw[4*i+3] if p=="origin" else
                      raw[4*i] if p in ("declared","known") else raw[4*i]+2*raw[4*i+1]
                      for p,i in questions(s)]
        vals=r["values"]
        require(len(vals)==len(expected),"probe count")
        stats=Counter(total=len(vals),wall=r["ns"],size=r.get("size",0),select=r.get("select",0))
        for i,(v,y) in enumerate(zip(vals,expected)):
            stats["decisions"]+=v==y
            stats["answered"]+=v is not None
            stats["correct"]+=v==y and v is not None
            stats["wrong"]+=v!=y and v is not None
            if kind=="bridge":
                stats["valid"]+=y
                stats["accepted"]+=bool(v) and y
                stats["false"]+=bool(v) and not y
            if kind=="memory":
                purpose=list(questions(s))[i][0]
                stats[purpose]+=v==y
                stats["bad_discard"]+=purpose=="discarded" and v is not None and v!=y
        out[name]=dict(stats)
    return out
