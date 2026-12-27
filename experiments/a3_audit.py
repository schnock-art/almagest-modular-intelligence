"""Reconstruct outcomes and primary effects from saved records without the main reducer."""
from collections import Counter
import subprocess
import json
from statistics import mean,median
import sys
from m314_store import BASE,atomic,encode
from a3_tasks import GROUPS,history,targets,ROUTES


def require(cond):
    if not cond:
        raise ValueError("audit failed")


def truth(c):
    v=[x*dict(s=1000,cm=10).get(u,1) for x,u in zip(c["ports"],c["units"],strict=True)]
    if c["goal"]=="closed":
        lo=(set(x for x,y in c["links"])-set(y for x,y in c["links"])).pop()
        hi=(set(y for x,y in c["links"])-set(x for x,y in c["links"])).pop()
        return v[3-lo-hi] in range(v[lo],v[hi]+1)
    if c["goal"]=="route":
        reached={v[0]}
        for _ in range(v[2]):
            reached |= {y for x,y in c["links"] if x in reached}
        return v[1] in reached
    if c["goal"]=="precedes":
        return max(v[:2])<min(v[2:])
    return v[1:].count(v[0])>0


def fresh_worker(blocks):
    """Exploratory replay outside the original worker and measurement windows."""
    from a3 import BIN, rpc, acquire, run
    with subprocess.Popen([BIN], stdin=-1, stdout=-1) as worker:
        call=rpc(worker)
        for b in blocks:
            seed=b["seed"]
            panel=targets(seed)[2:14]
            for j in (0,1):
                acquire(call,history(seed,j)[::-1])
                actual=run(call,"hybrid",panel)
                require(actual["routes"]==b["populations"][GROUPS[j]]["cold"]["routes"][2:14])
            rows=[]
            for i in range(6):
                other=history(100000+seed*6+i,4)
                rows.extend(r for r in other if r["example"]["goal"]!="closed"
                            and r["example"]["revision"]==1)
            require(len({r["example"]["evidence"] for r in rows})==36)
            for r in rows[-6:]:
                r["example"]["revision"]=0
            acquire(call,rows)
            actual=run(call,"hybrid",panel)
            require(actual["routes"]==b["populations"]["empty"]["cold"]["routes"][2:14])
            require(all(t["Ok"]["reused"]==0 for t in actual["results"]))
    return len(blocks)


def audit(path):
    d=json.loads((path/"raw.json").read_bytes())
    summary=json.loads((path/"summary.json").read_bytes())
    ratios=[]
    h1=[]
    h3=[]
    h4=[]
    break_even=[]
    failures=Counter()
    counts=Counter()
    for b in d["blocks"]:
        panel=targets(b["seed"])
        pops=b["populations"]
        ctrl=b["controls"]
        for j,g in enumerate(GROUPS):
            x=pops[g]
            h=history(b["seed"],j)
            require(x["stats"][0]==len(h))
            require(not h or sum(s["example"]["revision"]==1 for s in h)==30)
            require(x["warm"]["routes"]==x["cold"]["routes"])
            for r,task in zip(x["cold"]["results"],panel,strict=True):
                if task["level"]<0:
                    require("Err" in r)
                    failures[r["Err"]]+=1
                    continue
                t=r["Ok"]
                require(t["answer"]==str(all(map(truth,task["problem"]["clauses"]))).lower())
                require(t["steps"]<=task["problem"]["budget"])
                for clause,slot in zip(task["problem"]["clauses"],t["maps"],strict=True):
                    if clause["goal"]=="closed":
                        a,m,z=slot["permutation"]
                        require(sorted(clause["links"])==sorted([[a,m],[m,z]]))
                if t["reused"]:
                    counts["with_source"]+=1
                if t["reused"]>=2:
                    counts["multiple_sources"]+=1
                counts["correct"]+=1
        for name,x in b["methods"].items():
            for t,r in zip(panel,x["results"],strict=True):
                if t["level"]<0:
                    require("Err" in r)
                else:
                    require(r["Ok"]["answer"]==str(all(map(truth,t["problem"]["clauses"]))).lower())
        require(b["methods"]["constraint"]["routes"]==b["methods"]["hybrid"]["routes"])
        require(all(r["Ok"]["reused"]==1 for r in b["sanity"]))
        for i in range(2):
            for action,target in [("swap",1-i),("clear",5),("clone",i),("reverse",i),("restore",i)]:
                require(ctrl[action+str(i)]["routes"]==pops[GROUPS[target]]["cold"]["routes"])
        rates=[]
        source={x["id"]:x for x in history(b["seed"],4)}
        for m in ("structural","identity"):
            hits=0
            for task,r in zip(panel[2:27],b["methods"][m]["results"][2:27],strict=True):
                valid=set(ROUTES) if task["kind"]=="shared" else set(ROUTES)-{"chain"} if task["kind"]=="wide" else {
                    dict(time="clock",network="path",rule="set")[task["kind"]]}
                hits+=any(v["recipe"] in valid and source[v["id"]]["example"]["revision"]==1
                          for v in r["Ok"]["candidates"][0][:3])
            rates.append(hits/25)
        h1.append(rates[0]-rates[1])
        for i in range(2,14):
            routes=[pops[g]["cold"]["routes"][i] for g in GROUPS]
            h3.append(int(routes[0]!=routes[1])-int(routes[6]!=routes[7]))
            h4.append(int(ctrl["swap0"]["routes"][i]==routes[1])-int(routes[0]==routes[1]))
        times={m:median(x[m] for x in b["timings"]) for m in b["timings"][0]}
        ratios.append(1-times["hybrid"]/times["compiler"])
        if ratios[-1]>0:break_even.append(b["populations"]["balanced"]["ns"]/(times["compiler"]-times["hybrid"]))
    for k,v in zip(["H1","H2","H3","H4"],[h1,ratios,h3,h4],strict=True):
        require(abs(mean(v)-summary["primary"][k][0])<1e-9)
    result=dict(fresh_worker_blocks=fresh_worker(d["blocks"]),
                counts=counts,refusals=failures,break_even_blocks=len(break_even),
                worst_saving=min(ratios),best_saving=max(ratios))
    atomic(path/"audit.json",encode(result))
    print(result)


if __name__=="__main__":
    audit(BASE/"a3"/str(int(sys.argv[1])))
