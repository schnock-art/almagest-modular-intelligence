"""Exploration policies use only observed labels and candidate predictions."""
import random
from time import perf_counter_ns as now
from a4_tasks import episode,misleading,ORDERS,wire

POLICIES="passive natural equal explore diversity disagreement counter repeat decline".split()
HISTORIES="restricted balanced accidental".split()


def evaluate(r,x):
    def atom(a):
        d=x[a["right"]]-x[a["left"]]
        return d>0 if a["strict"] else d>=0
    a=atom(r["first"])
    if not r["second"]:
        return a
    b=atom(r["second"])
    return (a or b) if r["either"] else (a and b)


def acquire(x):
    return x[1]-x[0]>=0


def begin(seed,h):
    if h=="restricted":
        return misleading(seed)
    if h=="balanced":
        values=ORDERS
    else:
        values=[(i%3,(i+1)%3,i%3) for i in range(24)]
    return [episode("b"+str(i),v,acquire(v),i>=16) for i,v in enumerate(values)]


def choose(policy,record,space,pool,t,seen,draw):
    if policy=="decline" or (policy in ("counter","disagreement") and len(record["surviving"])<=1):
        return None
    if policy=="equal":
        return ORDERS[t%27]
    if policy=="counter":
        return record["investigate"]
    if policy=="diversity":
        return max(pool,key=lambda x:min(sum(abs(a-b) for a,b in zip(x,y)) for y in seen))
    if policy=="disagreement":
        def score(x):
            n=sum(evaluate(space[j],x) for j in record["surviving"])
            return min(n,len(record["surviving"])-n)
        return max(pool,key=score)
    if policy=="natural" or (policy=="explore" and draw>.25):
        return next((x for x in pool if evaluate(record["candidate"],x)),pool[0])
    return pool[0]


def trajectory(call,seed,space,h,p):
    rng=random.Random(seed)
    pools=[(rng.sample(ORDERS,8),rng.random()) for _ in range(12)]
    start=now()
    rows=begin(seed,h)
    seen=[r["input"]["values"] for r in rows]
    transitions=[]
    first=None
    costs=[]
    record=call("fit",[rows,False])["record"]
    initial=record["candidate"]
    for t,(pool,draw) in enumerate(pools):
        if p=="repeat":
            x=seen[0]
        else:
            x=choose(p,record,space,pool,t,seen,draw)
        if x is None:
            break
        # Use a real A1 execution for the selected observation before buying its label.
        answer=call("execute",[record["candidate"],[wire(x,"query")]])[1][0]["Ok"]
        if answer!=evaluate(record["candidate"],x):
            raise ValueError("proposal")
        y=acquire(x)
        if answer!=y and first is None:
            first=t+1
        rows.append(episode("q"+str(t),x,y,False,"replay" if p=="repeat" else "observed",
                            rows[0]["root"] if p=="repeat" else None))
        seen.append(x)
        old=record
        record=call("fit",[rows,False])["record"]
        transitions.append([x,answer,y,len(record["surviving"]),record["status"]])
        costs.append(now()-start)
    ns=now()-start
    rule=record["candidate"]
    outputs=call("execute",[rule,[wire(x,"audit"+str(i)) for i,x in enumerate(ORDERS)]])[1]
    failures=sum(r["Ok"]!=acquire(x) for r,x in zip(outputs,ORDERS,strict=True))
    return dict(initial=initial,final=rule,first=first,ns=ns,path=transitions,
                costs=costs,errors=failures,status=record["status"],excluded=record["excluded"])


def revision(call,seed):
    rows=misleading(seed)
    old=call("fit",[rows,False])
    witness=episode("tie",[2,2,0],True,True)
    refuted=call("fit",[rows+[witness],False])
    training=dict(witness,check=False)
    revised=call("fit",[rows+[training,episode("new",[8,8,7],True,True)],False])
    obsolete=call("fit",[rows+[training,episode("conflict",[2,2,0],False)],False])
    return dict(initial=old,counterexample=refuted,revision=revised,obsolete=obsolete)
