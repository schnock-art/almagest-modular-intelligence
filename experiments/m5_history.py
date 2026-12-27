"""Exploratory online support replay. Execute A3 independently at checkpoints."""
from collections import Counter
import random
from time import perf_counter_ns as clock

from a3 import acquire,run
from a3_tasks import GROUPS,ROUTES,history,targets,clause

MODES = ["natural","equal","external","explore","diverse","frozen","reverse_tie"]
ENVS = ["stable","varied","relational","contrary","shift"]
HORIZONS = [10,100,1000,10000]


def exposures(seed,env,n):
    rng=random.Random(seed)
    rows=[]
    for t in range(n):
        mode=env if env!="shift" else ("relational" if (t//250)%2==0 else "contrary")
        external={"stable":0,"varied":rng.randrange(4),"relational":1,"contrary":2}[mode]
        rows.append((external,rng.random(),rng.randrange(4)))
    return rows


def initial(seed,j):
    return [(r["example"]["evidence"],ROUTES.index(r["recipe"])) for r in history(seed,j)
            if r["example"]["goal"]=="closed" and r["example"]["revision"]==1]


def replay(seed,j,mode,events):
    memory=initial(seed,j)
    votes=Counter(k for _,k in memory)
    log=[]
    choices=[0]*4
    forgotten=explored=0
    start=clock()
    for i,(outside,draw,random_route) in enumerate(events):
        order=range(3,-1,-1) if mode=="reverse_tie" else range(4)
        route=max(order,key=lambda k:votes[k]) if memory else 0
        if mode=="equal":
            route=i%4
        elif mode=="external" or draw<.20:
            route=outside
        elif mode=="explore" and draw<.35:
            route=random_route
            explored+=1
        choices[route]+=1
        if mode!="frozen":
            if len(memory)==24:
                victim=0
                if mode=="diverse":
                    common=max(range(4),key=lambda k:votes[k])
                    victim=next(i for i,item in enumerate(memory) if item[1]==common)
                votes[memory.pop(victim)[1]]-=1
                forgotten+=1
            memory.append((f"shared-{i}",route))
            votes[route]+=1
        if i+1 in HORIZONS:
            pick=max(range(4),key=lambda k:votes[k]) if memory else 0
            log.append(dict(t=i+1,route=pick,choices=choices.copy(),memory=memory.copy(),
                            forgotten=forgotten,explored=explored,ns=clock()-start))
    return log


def materialize(memory):
    return [dict(id=str(i),recipe=ROUTES[k],example=clause("closed",[1,2+i%6,7],"count",
                [[0,1],[1,2]],source,"support",str(i))) for i,(source,k) in enumerate(memory)]


def trajectory(call,seed,pilot):
    rows=[]
    panel=targets(seed)[2:14]
    for env in ENVS[:1] if pilot else ENVS:
        events=exposures(seed,env,1000 if pilot else 10000)
        for mode in MODES:
            for j,g in enumerate(GROUPS):
                checkpoints=replay(seed,j,mode,events)
                for item in checkpoints:
                    memory=item.pop("memory")
                    item["members"]=memory
                    # Rebuild from the sufficient support statistic, without target labels.
                    a=acquire(call,materialize(memory))
                    r=run(call,"hybrid",panel)
                    if any(route!=[ROUTES[item["route"]]] for route in r["routes"]):
                        raise ValueError("support replay diverged")
                    item.update(acquire=a["ns"],solve=r["ns"],bytes=a["stats"][1])
                    if env=="shift" and mode=="natural" and j in (0,1):
                        call("save",j)
                        acquire(call,materialize(memory[::-1]))
                        if run(call,"hybrid",panel)["routes"]!=r["routes"]:
                            raise ValueError("insertion order")
                        call("load",j)
                        if run(call,"hybrid",panel)["routes"]!=r["routes"]:
                            raise ValueError("restore")
                        if j==0:
                            call("save",100+item["t"])
                        else:
                            call("load",100+item["t"])
                            donor=next(x for x in rows[-1]["points"] if x["t"]==item["t"])
                            if any(y!=[ROUTES[donor["route"]]] for y in run(call,"hybrid",panel)["routes"]):
                                raise ValueError("transplant")
                rows.append(dict(env=env,mode=mode,group=g,points=checkpoints))
    return rows
