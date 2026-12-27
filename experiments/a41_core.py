"""A4.1 private version spaces. No oracle or generator access in these decisions."""
from collections import Counter
from itertools import product
from time import perf_counter_ns as clock

from a4_tasks import wire

# One representative of each weak order, including equality.
def rank(v):
    keys=sorted(set(v))
    return tuple(keys.index(t) for t in v)


DOMAIN=sorted({rank(x) for x in product(range(3),repeat=3)})
FULL=(1<<len(DOMAIN))-1


def compile_table(call):
    rules=call("space",None)
    queries=[wire(x,"q"+str(j)) for j,x in enumerate(DOMAIN)]
    table=[]
    for rule in rules:
        _,answers=call("execute",[rule,queries])
        table.append(sum(int(v["Ok"])<<i for i,v in enumerate(answers)))
    if len(set(table))!=len(rules):
        raise ValueError("noncanonical table")
    return table,rules


def bit(mask,i):
    return (mask>>i)&1


def compatible(table,rows):
    mask=values=0
    for i,y in rows:
        if bit(mask,i) and bit(values,i)!=y:
            return []
        mask|=1<<i
        values|=int(y)<<i
    return [j for j,m in enumerate(table) if m&mask==values]


def evidence(rows,table):
    # (order, outcome, visible root or None, origin, observable signal)
    roots=set()
    used=[]
    signatures=set()
    sensors=Counter()
    flags=Counter()
    for i,y,root,origin,signal in rows:
        if origin!="observation":
            flags["derivative"]+=1
            continue
        if root is None:
            flags["unverified"]+=1
        elif root in roots:
            flags["repeat"]+=1
            continue
        else:
            roots.add(root)
        # Quantised signal similarity is only a reason for caution.
        fingerprint=(i,signal//4)
        sensors[signal//4]+=1
        if fingerprint in signatures:
            flags["similar"]+=1
        signatures.add(fingerprint)
        used.append((i,y))
    keep=compatible(table,used)
    covered=sorted({i for i,_ in used})
    status="ambiguous"
    if not used:
        status="insufficient"
    elif not keep:
        status="inconsistent" if len(set(used))>len(covered) else "outside_observed_grammar"
    elif len(keep)==1:
        status="supported" if len(covered)>=10 and len(roots)>=10 and len(signatures)>=10 else "insufficient"
    return dict(status=status,keep=keep,covered=covered,missing=sorted(set(range(13))-set(covered)),
                roots=len(roots),flags=dict(flags),clusters=len(signatures),
                dependence_warning=max(sensors.values(),default=0)>=4 or flags["repeat"]>0 or flags["derivative"]>0)


def restrict(rows):
    # rows contain context features and whether the original prediction agreed.
    # Infer all separating cuts. Abstain between the last positive and first failure.
    if not rows or len({ok for _,ok in rows})<2:
        return []
    cuts=[]
    for j,column in enumerate(zip(*(v for v,_ in rows))):
        for sign in (1,-1):
            lower=max(sign*x for x,(_,ok) in zip(column,rows) if ok)
            upper=min(sign*x for x,(_,ok) in zip(column,rows) if not ok)
            if lower<upper:
                cuts.append([j,sign,lower,upper])
    return cuts


def permits(cuts,v):
    return bool(cuts) and all(sign*v[j]<=lo for j,sign,lo,_ in cuts)


def decide(table,ids,available,seen,policy,prices,goal=None,value=0):
    if not ids:
        return None,"incompatible",0
    if len(ids)==1:
        return None,"identified",0
    if goal is not None and len({bit(table[j],goal) for j in ids})==1:
        return None,"goal_agreement",0
    if not available:
        return None,"unavailable",0
    if policy in ("passive","random","rotate","stratified"):
        return available[0],"scheduled",None
    if policy=="confirm":
        return max(available,key=lambda i:bit(table[ids[0]],i)),"predicted_positive",None
    if policy=="diverse":
        return max(available,key=lambda i:min((sum(abs(a-b) for a,b in zip(DOMAIN[i],DOMAIN[q])) for q in seen),default=0)),"distance",None
    if policy=="boundary":
        return max(available,key=lambda i:3-len(set(DOMAIN[i]))),"ties",None
    scores=[]
    for i in available:
        yes=sum(bit(table[j],i) for j in ids)
        balance=min(yes,len(ids)-yes)
        gain=2*yes*(len(ids)-yes)/len(ids)**2
        score=balance
        if policy=="price":
            score=gain/prices[i]
        if policy=="voi":
            # Expected removal of the need for a direct fallback under a uniform candidate prior.
            prob=0
            for label in (0,1):
                subset=[bit(table[j],goal) for j in ids if bit(table[j],i)==label]
                if len(set(subset))==1:
                    prob+=len(subset)/len(ids)
            score=prob*value-prices[i]
        scores.append((score,i,gain))
    best,i,gain=max(scores)
    if policy=="voi" and best<=0:
        return None,"defer",gain
    return i,"split",gain


def investigate(table,initial,order,policy,buy,prices,limit=10,goal=None,value=0,population="all",reverse=False):
    start=clock()
    rows=list(initial)
    original=compatible(table,rows)
    if reverse:
        original.reverse()
    if population=="diverse":
        picked=original[:1]
        while len(picked)<min(4,len(original)):
            picked.append(max(original,key=lambda j:min((table[k]^table[j]).bit_count() for k in picked)))
        original=picked
    elif population!="all":
        original=original[:int(population)]
    ids=original
    history=[]
    acquisition=selection=0
    while True:
        seen=[j for j,_ in rows]
        choices=[j for j in order if j not in seen]
        if policy=="pool":
            choices=choices[:4]
        if policy=="mixed":
            action="confirm" if len(history)%3 else "counter"
        else:
            action=policy
        before=clock()
        q,reason,gain=decide(table,ids,choices,seen,action,prices,goal,value)
        selection+=clock()-before
        if q is None or len(history)>=limit:
            if q is not None:
                reason="budget"
            break
        before=clock()
        y=buy(q)
        acquisition+=clock()-before
        rows.append((q,y))
        previous=ids
        ids=[j for j in ids if bit(table[j],q)==y]
        history.append([q,y,len(previous),len(ids),reason,gain])
    return dict(initial=initial,start=original,ids=ids,path=history,stop=reason,
                ns=clock()-start,buy_ns=acquisition,selection_ns=selection)


def retain(rows,method,cap,priority):
    # Records carry only order ID and outcome. Ties use the shared random priority.
    count=Counter(i for i,_ in rows)
    def score(j):
        i,y=rows[j]
        x=DOMAIN[i]
        if method=="rare":
            return -count[i]
        if method=="boundary":
            return 3-len(set(x))
        if method=="support":
            return int(y==bit(priority,i))
        if method=="contradiction":
            return int(y!=bit(priority,i))
        return 0
    ranked=sorted(range(len(rows)),key=score,reverse=True)
    if method in ("representative","strategic"):
        picked=[]
        for j in ranked:
            if rows[j][0] not in [rows[k][0] for k in picked]:
                picked.append(j)
        if method=="strategic":
            picked.sort(key=lambda j:int(rows[j][1]!=bit(priority,rows[j][0])),reverse=True)
        ranked=picked+[j for j in ranked if j not in picked]
    return [rows[j] for j in ranked[:cap]]
