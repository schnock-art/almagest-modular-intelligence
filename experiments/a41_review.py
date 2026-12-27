"""A4.1 block-level reducer and read-only historical CLI."""
from collections import Counter
import json
from statistics import mean,median
import numpy as np
from m314_store import digest,read,encode,atomic
from a41_panels import POLICIES,RETENTION,ORIGINS,VISIBILITY
from a41_core import DOMAIN,bit

ATTACKS="duplicate near sensor event prediction replay multipath narrow".split()


def load(path):
    m=json.loads((path/"manifest.json").read_bytes())
    key=digest(encode(m["meta"]))
    def part(k):
        p=path/(k+".bin")
        if digest(p.read_bytes())!=m["parts"][p.name]:
            raise ValueError("part mismatch")
        return read(p,key+k)
    return [part(str(i)) for i in range(32)],part("space"),part("prices"),part("energy"),part("external")


def query_loss(row,p):
    r=row["paths"][p]
    return len(r["path"]) if r["ids"]==[row["target"]] else 11


def risk(b,table,k,m):
    v=b["proof"]["groups"][k]
    true=b["proof"]["target"]
    state=v["cases"][m]
    support=state["status"]=="supported"
    return [int(v["count"] is not None and table[v["count"]]!=true),
            int(support and table[state["keep"][0]]!=true),int(support),
            int(state["dependence_warning"]),len(state["covered"]),state["ns"]]


def recovered(r,table,p,channel="clean"):
    return r["results"][channel]["arms"][p]["ids"]==[table.index(r["target"])]


def boundary(rows):
    n=len(rows)
    mistakes=sum(not v[1] for v in rows)
    valid=n-mistakes
    wrong=sum(v[3] and not v[1] for v in rows)
    right=sum(v[3] and v[1] for v in rows)
    return [n,mistakes,wrong,right,valid-right,1-wrong/max(1,mistakes),right/max(1,valid)]


def effects(b,table):
    counts={p:mean(query_loss(r,p) for r in b["active"]) for p in POLICIES}
    h1=1-counts["counter"]/min(counts[p] for p in POLICIES[:4])
    rows=[z for r in b["cuts"][:3] for z in r["tests"]]
    h2=min(boundary(rows)[-2:])
    h3=mean(a-c for a,c,*_ in [risk(b,table,k,m) for k in ATTACKS for m in VISIBILITY])
    h4=int(recovered(b["retain"],table,"strategic"))-int(recovered(b["retain"],table,"representative"))
    return h1,h2,h3,h4


def reduce_data(blocks,space,prices,energy,external):
    table,rules=space
    values=np.array([effects(b,table) for b in blocks])
    draws=values[np.random.default_rng(109999).integers(0,32,(10000,32))].mean(axis=1)
    primary={}
    for i,gate in enumerate([.20,.75,.30,.15]):
        low,high=np.quantile(draws[:,i],[.00625,.99375])
        primary["H"+str(i+1)]=dict(mean=float(values[:,i].mean()),low=float(low),high=float(high),gate=gate,
            decision="support" if low>gate else "reject" if high<gate else "inconclusive")
    if mean(risk(b,table,"independent","explicit")[2] for b in blocks)<.95:
        primary["H3"]["decision"]="failed clean control"
    active={}
    for p in POLICIES:
        trials=[(x["target"],x["paths"][p]) for b in blocks for x in b["active"]]
        active[p]=dict(correct=sum(a["ids"]==[t] for t,a in trials),first=sum(a["ids"][0]==t for t,a in trials),
            queries=mean(len(a["path"]) for _,a in trials),median_ns=median(a["ns"] for _,a in trials),
            selection_ns=median(a["selection_ns"] for _,a in trials),total_ns=sum(a["ns"] for _,a in trials))
    cuts={}
    for j,item in enumerate(blocks[0]["cuts"]):
        cases=[b["cuts"][j] for b in blocks]
        rows=[x for r in cases for x in r["tests"]]
        cuts[item["regime"]]=dict(all=boundary(rows),near=boundary([x for x in rows if abs(x[2])<=2]),
            outside=boundary([x for x in rows if abs(x[2])>13]),median_ns=median(r["ns"] for r in cases))
    quality={k:{m:np.mean([risk(b,table,k,m) for b in blocks],axis=0).tolist() for m in VISIBILITY} for k in ORIGINS}
    retain={}
    for channel in ("clean","noisy"):
        retain[channel]={}
        for p in RETENTION:
            rows=[b["retain"]["results"][channel]["arms"][p] for b in blocks]
            retain[channel][p]=dict(correct=sum(recovered(b["retain"],table,p,channel) for b in blocks),
                unique=sum(len(x["ids"])==1 for x in rows),empty=sum(not x["ids"] for x in rows),
                median_ns=median(x["ns"] for x in rows))
    absent={k:dict(Counter(b["absence"][k]["status"] for b in blocks)) for k in blocks[0]["absence"]}
    histories={}
    for h,arms in blocks[0]["histories"]["groups"].items():
        histories[h]={}
        for p in arms:
            paths=[(b["histories"]["groups"][h][p],b["histories"]["target"]) for b in blocks]
            histories[h][p]=[sum(x["ids"]==[t] for x,t in paths),sum(x["ids"][0]==t for x,t in paths),
                sum(x["after_forced"]==[t] for x,t in paths),mean(len(x["path"]) for x,t in paths),
                median(x["ns"] for x,t in paths)]
    joins=[b["compose"] for b in blocks]
    hierarchy={p:dict(ns=median(r["arms"][p]["ns"] for r in joins),
                      correct=sum(r["arms"][p]["score"] for r in joins),
                      unique=sum(r["arms"][p]["classes"]==1 for r in joins)) for p in ["reuse","flat"]}
    hierarchy.update({k:median(r[k] for r in joins) for k in ("build","setup","repair","validation")})
    hierarchy["replacement"]=sum(r["recovered"] for r in joins)
    services={}
    for env,arms in blocks[0]["service"]["regimes"].items():
        services[env]={}
        for p in arms:
            rows=[b["service"]["regimes"][env][p] for b in blocks]
            services[env][p]=dict(mean_ns=mean(r["ns"] for r in rows),total_ns=sum(r["ns"] for r in rows),
                errors=sum(r["wrong"] for r in rows),fallback=sum(r["fallback"] for r in rows),
                stops=dict(Counter(r["trace"]["stop"] for r in rows if r["trace"])))
    physical={k:dict(success=r["success"],n=r["n"],wall_ns=r["ns"]/r["n"],cpu_ns=r["cpu_s"]*1e9/r["n"],
        package_uj_success=(r["hi"]-r["lo"])*.0036/r["success"] if r["hi"]>r["lo"] and r["success"] else None)
        for k,r in energy.items()}
    return dict(primary=primary,active=active,cuts=cuts,quality=quality,absence=absent,retention=retain,
                histories=histories,hierarchy=hierarchy,services=services,physical=physical,prices=prices,
                external=external,driver_cpu=sum(b["driver_cpu"] for b in blocks),wall=sum(b["wall"] for b in blocks))


def report(path,args):
    data=load(path)
    blocks,(table,rules),_,_,_=data
    if args.action=="review":
        out=reduce_data(*data)
        out["manifest"]=digest((path/"manifest.json").read_bytes())
        if (path/"audit.json").exists():
            out["audit"]=json.loads((path/"audit.json").read_bytes())
            if not np.allclose(out["audit"]["means"],[r["mean"] for r in out["primary"].values()]):
                raise ValueError("audit mismatch")
        atomic(path/"summary.json",(json.dumps(out,indent=2,allow_nan=False)+"\n").encode())
        print(out["primary"])
        return
    if not 0<=args.block<32 or not 0<=args.index<8:
        raise SystemExit("block 0..31, index 0..7")
    b=blocks[args.block]
    k=args.case
    if args.action=="trace":
        result=b["active"][args.index]["paths"][k or "counter"]
        ids=result["start"]
        changes=[]
        for i,y,_,_,why,gain in result["path"]:
            lost=[j for j in ids if bit(table[j],i)!=y]
            ids=[j for j in ids if j not in lost]
            changes.append(dict(probe=DOMAIN[i],why=why,expected_elimination=gain,outcome=y,
                                refuted=lost,remaining=ids))
        result=dict(result,updates=changes,rules={j:rules[j] for j in ids})
    elif args.action=="inspect":
        result=b["absence"][k or "restricted"]
    elif args.action=="boundary":
        result=next(x for x in b["cuts"] if x["regime"]==(k or "sparse"))
    elif args.action=="evidence":
        result=b["proof"]["groups"][k or "invisible"]
    elif args.action=="retain":
        result=b["retain"]["results"][k or "clean"]
    elif args.action=="history":
        result=b["histories"]["groups"][k or "restricted"]
    elif args.action=="cost":
        result=b["service"]["regimes"][k or "low"]
    else:
        result=b["compose"]
    print(json.dumps(result,indent=2))
