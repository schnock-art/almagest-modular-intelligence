"""Independent checks on saved M5 evidence. No cache implementation imported."""
import sys
import json
from statistics import median,mean
import numpy as np

from m314_store import BASE,ROOT,digest,encode,read,atomic
from m5_design import jobs,stream


def require(ok):
    if not ok:
        raise ValueError("M5 evidence mismatch")


def load(path):
    meta=json.loads((path/"manifest.json").read_bytes())
    key=digest(encode(meta["meta"]))
    def part(name):
        p=path/(name+".bin")
        require(digest(p.read_bytes())==meta["parts"][p.name])
        return read(p,key+name)
    return [part(str(i)) for i in range(24)],part("extra"),[part("h"+str(i)) for i in range(6)]


def audit(path):
    blocks,extra,histories=load(path)
    worst=0.
    count=0
    effects=[]
    for i,b in enumerate(blocks):
        seed=b["seed"]
        require(seed==101000+i)
        for kind,rows in b["traces"].items():
            cache={}
            first=[]
            for j,x in zip(jobs(seed,kind),rows,strict=True):
                key,v,n,q=j
                d=x["dependency"]
                require([d["key"],d["revision"],d["n"]]==j[:3])
                if (key,v) not in cache:
                    a=np.fromfunction(lambda u,w: ((u+w+key*3+u*w+v)%17)/20,(n,n))
                    np.fill_diagonal(a,n+2+v)
                    cache[key,v]=np.linalg.inv(a)
                expected=cache[key,v]@((np.arange(n)*7+q*13)%37-18)
                delta=float(np.max(np.abs(expected-x["result"])))
                require(delta<1e-9)
                worst=max(worst,delta)
                count+=1
                first.append(float(expected[0]))
            for cell in ([kind,"small"] if kind=="drift" else [kind]):
                for r in b["cells"][cell].values():
                    require(abs(sum(first)-r["sum"])<1e-7)
        for cell,arms in b["cells"].items():
            for r in arms.values():
                require(r["stats"]["records"]<=(3 if cell=="small" else 6))
                require(r["stats"]["peak"]<=(32768 if cell=="small" else 65536))
                require(len(r["times"])==3 and min(r["times"])>0)
        aggregate={}
        for k,runs in b["scenarios"].items():
            seq=stream(b["bank"],seed,k)
            for p,r in runs.items():
                total=missed=0
                stamp=None
                price=None
                for t,(x,(probe,use,clock)) in enumerate(zip(seq,r["rows"],strict=True)):
                    if p in ("context","indefinite","periodic","never"):
                        age=t-stamp if stamp is not None else 0
                        expired=stamp is None or x["rev"]!=seq[stamp]["rev"]
                        due=(p=="periodic" and age>=8) or (p=="context" and age>=4 and age*x["demand"]>=72)
                        require(probe==((expired or due) and p!="never"))
                    if probe:
                        price=x["trial"]
                        stamp=t
                        total+=sum(price)+x["setup"]
                    n=x["demand"]
                    require(use==(price is not None and n*price[0]>n*price[1]+x["setup"]))
                    paid=x["service"][use]*n+int(use)*x["setup"]
                    total+=paid+clock
                    missed+=paid-min(x["service"][0]*n,x["service"][1]*n+x["setup"])
                require([total,missed]==[r["cost"]["total"],r["cost"]["missed"]])
                a=aggregate.setdefault(p,[0,0])
                a[0]+=total
                a[1]+=missed
        times={k:{p:median(r["times"]) for p,r in arms.items()} for k,arms in b["cells"].items()}
        a,m=times["stable"],times["mixed"]
        c,y,z=[aggregate[p] for p in ("context","indefinite","periodic")]
        effects.append([1-a["lru"]/a["never"],1-m["threshold"]/min(m["never"],m["lru"]),
            mean(1-times[k]["adaptive"]/min(times[k][p] for p in ("lru","lfu","fifo")) for k in ("drift","small")),
            min((y[1]-c[1])/y[0]-.01,1.02-c[0]/z[0])])
    graph_count=0
    for n,edges,runs in extra["graphs"]:
        adj=[[] for _ in range(n)]
        for i,(u,v) in enumerate(edges):
            adj[u].append(v)
            stack=[i%n]
            seen=set()
            while stack:
                node=stack.pop()
                if node not in seen:
                    seen.add(node)
                    stack.extend(adj[node])
            mask=sum(1<<k for k in seen)
            for _,answers in runs:
                lo,hi=answers[i]
                require(mask==lo+(hi<<64))
            graph_count+=1
    if extra["latent"]:
        model=ROOT/"target/m31/identity__fixed__continuous__cartesian__paired__relu64x2__11.json"
        require(digest(model.read_bytes())==json.loads((path/"manifest.json").read_bytes())["meta"]["model"])
        layers=json.loads(model.read_bytes())["layers"]
        for x,(_,runs) in extra["latent"]:
            for i,l in enumerate(layers):
                x=np.array(x)@np.reshape(l["weights"],(l["input"],l["output"]))+l["bias"]
                if i<2:
                    x=np.maximum(x,0)
            for _,output in runs:
                require(np.max(np.abs(x-output))<1e-10)
    for history in histories:
        require(len(history)==280)
        for row in history:
            for x in row["points"]:
                votes=np.bincount([k for _,k in x["members"]],minlength=4)
                require(int(votes.argmax())==x["route"] and sum(x["choices"])==x["t"])
    audit=dict(vectors=count,max_error=worst,graphs=graph_count,latent=len(extra["latent"]),
               decisions=24*40*8*6,means=np.mean(effects,axis=0).tolist())
    atomic(path/"audit.json",encode(audit))
    print(audit)


if __name__=="__main__":
    audit(BASE/"m5"/str(int(sys.argv[1])))
