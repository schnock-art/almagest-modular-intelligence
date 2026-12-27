"""Source history generator and independent evaluator. No target labels go to Rust."""
import random
from itertools import permutations

ROUTES=["box","chain","order","witness"]
STRATEGIES=ROUTES+["path","clock","set"]
GROUPS=["spatial","relational","numerical","logical","balanced","empty","random1","random2"]
METHODS=["compiler","authored","identity","typed","metadata","structural","constraint","hybrid","economy"]


def clause(goal,ports,unit,links,source,tag,identity):
    return dict(goal=goal,ports=ports,units=[unit]*len(ports),frames=[1]*len(ports),
                links=links,directed=True,evidence=source,revision=1,tag=tag,identity=identity)


def history(seed,group):
    if group==5:
        return []
    rng=random.Random(seed*31+group)
    if group==4:
        pool=ROUTES*6
    else:
        weights=[1]*4
        if group<4:weights[group]=6
        pool=rng.choices(ROUTES,weights,k=24)
    pool+=["path","clock","set"]*2
    # Exactly six refused encounters in every active history.
    pool+=rng.choices(STRATEGIES,k=6)
    out=[]
    for i,recipe in enumerate(pool):
        obs=f"source-{seed}-{i}"
        args=obs,rng.choice(["gate","position","range"]),f"source-{i}"
        if recipe in ROUTES:
            lo=rng.randint(2,20)
            c=clause("closed",[lo,lo+rng.randint(-1,9),lo+7],"count",[[0,1],[1,2]],*args)
        elif recipe=="path":
            c=clause("route",[0,rng.choice([1,2]),3],"node",[[0,1]],*args)
        elif recipe=="clock":
            c=clause("precedes",[0,3,rng.randint(2,5),9],"ms",[],*args)
        else:
            c=clause("member",[rng.randint(1,5),1,3,5],"symbol",[],*args)
        if i>=30:
            c["revision"]=0
        out.append(dict(id=f"{rng.getrandbits(60):016x}",recipe=recipe,example=c))
    rng.shuffle(out)
    return out


def oracle(c):
    v=[x*{"cm":10,"s":1000}.get(u,1) for x,u in zip(c["ports"],c["units"],strict=True)]
    if c["goal"]=="closed":
        return all(v[i]<=v[j] for i,j in c["links"])
    if c["goal"]=="precedes":
        return v[1]<v[2]
    if c["goal"]=="member":
        return v[0] in v[1:]
    if c["goal"]=="route":
        a,b,n=v
        reach={(x,x) for x in range(n)}|set(map(tuple,c["links"]))
        for k in range(n):
            reach.update({(i,j) for i in range(n) for j in range(n)
                          if (i,k) in reach and (k,j) in reach})
        return (a,b) in reach
    raise ValueError("outside supported oracle")


def reference(rows):
    return [str(oracle(r["example"])).lower() if r["example"]["revision"]==1 else None for r in rows]


def targets(seed):
    rng=random.Random(seed+923)
    out=[]
    def add(label,level,clauses,valid=True,budget=32):
        obs=f"target-{seed}-{len(out)}"
        for i,c in enumerate(clauses):
            c["evidence"]=obs+str(i)
        expected=str(all(oracle(c) for c in clauses)).lower() if valid else None
        out.append(dict(kind=label,level=level,expected=expected,
                        problem=dict(observation=obs,clauses=clauses,budget=budget)))
    def band(i,unit="px",wide=False):
        base=rng.randrange(30,80)*10
        hi=base+(50 if wide else 10)
        x=rng.choice([base-1,base,hi,hi+1,base+4])
        p=rng.choice(list(permutations(range(3))))
        c=clause("closed",[[base,x,hi][j] for j in p],unit,
                 [[p.index(1),p.index(2)],[p.index(0),p.index(1)]],
                 "",rng.choice(["gate","position","allocation"]),f"receiver-{i}")
        c["frames"]=[17]*3
        if unit=="mm":
            c["ports"][p.index(0)]//=10
            c["units"][p.index(0)]="cm"
        return c
    # Exact structure and numerical rebinding controls.
    for i in range(2):
        add("familiar",i,[clause("closed",[5,8+i,12],"count",[[0,1],[1,2]],"","gate","source-0")])
    for i in range(12):
        add("shared",2+i%3,[band(i,["px","mm","count"][i%3])])
    for i in range(4):
        add("wide",4,[band(i,"mm",True)])
    def graph():
        n=rng.randrange(5,10)
        edges=[[i,j] for i in range(n) for j in range(n) if i!=j and rng.random()<.18]
        return clause("route",[n-1,1,n],"node",edges,"","range","dependency")
    def clock():
        return clause("precedes",[12,15,rng.randrange(14998,15004),17000],"ms",[],
                      "","position","schedule")|dict(units=["s","s","ms","ms"])
    def member():
        return clause("member",[rng.randrange(21,26),21,23,23,25],"symbol",[],"","gate","entitlement")
    for i in range(3):
        for name,fn in [("network",graph),("time",clock),("rule",member)]:
            add(name,4,[fn()])
    add("rectangle",5,[band(0),band(1)])
    add("dispatch",6,[clock(),graph(),member()])
    add("navigation",6,[band(1,"mm"),graph()])
    add("budget",5,[band(0)],True,3)
    for fault in ["unit","frame","revision","boundary","direction","fork","missing","inverted",
                  "cost","duplicate","unsupported","edge","undirected","temporal"]:
        c=band(0)
        if fault=="unit":c["units"][0]="ms"
        if fault=="frame":c["frames"][1]+=1
        if fault=="revision":c["revision"]=0
        if fault=="boundary":c["goal"]="open"
        if fault=="direction":c["directed"]=False
        if fault=="fork":c["links"]=[[0,1],[0,2]]
        if fault=="missing":c["ports"].pop()
        if fault=="inverted":c["links"]=[a[::-1] for a in c["links"]]
        if fault=="unsupported":c["units"]=["currency"]*3
        if fault=="edge":c=graph()|dict(links=[[0,17]])
        if fault=="undirected":c=graph()|dict(directed=False)
        if fault=="temporal":c=clock()|dict(ports=[20,10,1,2])
        add(fault,-1,[c,c.copy()] if fault=="duplicate" else [c],False,2 if fault=="cost" else 32)
        if fault=="duplicate":
            out[-1]["problem"]["clauses"][1]["evidence"]=c["evidence"]
    return out


def authored(problem):
    import copy
    p=copy.deepcopy(problem)
    for c in p["clauses"]:
        if c["goal"]=="closed":
            # The generator stores its two directed inequalities in reverse order on new layouts.
            e=c["links"]
            perm=[e[1][0],e[0][0],e[0][1]]
            for k in ("ports","units","frames"):
                c[k]=[c[k][j] for j in perm]
            c["links"]=[[0,1],[1,2]]
    return p
