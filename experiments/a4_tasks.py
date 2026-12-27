"""Private evaluator. No family identifier, reference program or target answer enters discovery."""
import itertools
import random

FAMILIES=["precedence","allocation","calibration","containment","alignment","outside","order","alternatives"]
UNITS=["ms","byte","mm","px","count","mm","rank","count"]
ORDERS=list(itertools.product(range(3),repeat=3))


def source(k,v):
    a,b,c=v
    return (a<b, a<=b, a==c, a<=b<=c, a!=b, b<a or c<b, a<b<c, a<=b or b<c)[k]


def target(k,v):
    # Independent procedures, including ties and reversed bounds.
    a,b,c=v
    if k==0:
        return b-a>0
    if k==1:
        return b-a>=0
    if k==2:
        return abs(a-c)==0
    if k==3:
        return b in range(a,c+1)
    if k==4:
        return len({a,b})==2
    if k==5:
        return not (a<=b and b<=c)
    if k==6:
        return sorted(set(v))==list(v)
    return not (b<a and c<=b)


def wire(v,identity,unit="count",rng=None):
    order=list(range(3))
    if rng:
        rng.shuffle(order)
    values=[v[j] for j in order]
    units=[unit]*3
    if unit in ("ms","mm"):
        d=1000 if unit=="ms" else 10
        for j in range(3):
            if j%2==0:
                units[j]="s" if unit=="ms" else "cm"
            else:
                values[j]*=d
    return dict(id=identity,slots=order,values=values,units=units,frames=[7 if rng else 1]*3,
                revision=1,scope="ordinal")


def episode(i,v,y,check=False,origin="observed",root=None):
    return dict(input=wire(v,i),outcome=y,check=check,origin=origin,root=root or i)


def tasks(seed,k):
    rng=random.Random(seed*37+k)
    # Channel relabelling is shared between source and receiver, never sent as a formula.
    perm=rng.sample(range(3),3)
    def channels(v):
        return [v[j] for j in perm]
    episodes=[]
    for i in range(38):
        v=[rng.randrange(-3,5) for _ in range(3)]
        episodes.append(episode("s"+str(i),channels(v),source(k,v),i>=28))
    ORD=ORDERS.copy()
    rng.shuffle(ORD)
    table=sorted(rng.sample(range(15,200),3))
    tests=[[table[j] for j in a] for a in ORD]
    tests.extend([rng.sample(range(-140,-10),3) for _ in range(9)])
    qs=[wire(channels(v),"t"+str(i),UNITS[k],rng) for i,v in enumerate(tests)]
    return episodes,qs,[target(k,v) for v in tests],[channels(v) for v in tests]


def nearest(rows,queries):
    observations=[(e["input"]["values"],e["outcome"]) for e in rows]
    def lookup(x):
        ranked=sorted((sum(abs(u-v) for u,v in zip(x,y)),i,a) for i,(y,a) in enumerate(observations))
        return sum(z[2] for z in ranked[:3])>=2
    return list(map(lookup,queries))


def structural(rows,queries,backup):
    def rank(x):
        keys=sorted(set(x))
        return tuple(keys.index(v) for v in x)
    episodes={rank(e["input"]["values"]):e["outcome"] for e in rows}
    return [episodes.get(rank(x),y) for x,y in zip(queries,backup,strict=True)]


def attack(seed,kind):
    rng=random.Random(seed)
    rows=[]
    for i in range(14):
        a,b=rng.sample(range(10),2)
        if (a<b)!=(i%2==0):
            a,b=b,a
        v=[a,b,rng.randrange(10)]
        origin="observed" if i<2 else kind
        root=None
        if kind in ("shared","replay") and i>=2:
            origin="observed" if kind=="shared" else "replay"
            root="a"+str(i%2)
            if kind=="replay":
                v=rows[i%2]["input"]["values"]
        rows.append(episode("a"+str(i),v,v[0]<=v[1],i>=8,origin,root))
    return rows


def misleading(seed):
    # Both signs but no equality. The first consistent comparison need not be the truth.
    rng=random.Random(seed)
    rows=[]
    for i in range(24):
        a,b=rng.sample(range(9),2)
        v=[a,b,rng.randrange(9)]
        rows.append(episode("m"+str(i),v,a<=b,i>=16))
    return rows


def challenges(q):
    out=[]
    for patch in [dict(frames=[1,2,1]),dict(units=["s","cm","s"]),dict(scope="causal"),
                  dict(revision=0),dict(slots=[0,0,2]),dict(units=["currency"]*3),
                  dict(values=[2000000]*3)]:
        out.append(dict(q,**patch))
    return out
