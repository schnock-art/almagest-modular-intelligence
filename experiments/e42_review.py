"""Review frozen E4.2 records without invoking a model."""
from collections import Counter,defaultdict
from copy import deepcopy
from decimal import Decimal
import json
import re
from statistics import median
import subprocess
from time import perf_counter_ns as now

import numpy as np
from a2_audit import envelope
from e42 import BLOCKS,BRIDGE,MODELS,DOC,body,tasks,read,atomic,encode,digest
from e42_bridge import apply,score


def target(c):
    if c["invalid"]:
        return "refuse"
    a,b=map(envelope,c["words"][1::3])
    if a[1]<=0 or b[1]<=25000 or b[1]-a[0]<10000:
        return "false"
    if a[0]>0 and b[0]>25000 and b[0]-a[1]>=10000:
        return "true"
    return "unknown"


def edits(a,b):
    costs=list(range(len(b)+1))
    for i,x in enumerate(a):
        row=[i+1]
        for j,y in enumerate(b):
            row.append(min(costs[j]+(x!=y),row[-1]+1,costs[j+1]+1))
        costs=row
    return costs[-1]


def vision(r,c,worker):
    t=now()
    if "record" in r:
        text="\n".join(v["text"] for v in r["record"]["tokens"])
        y=r["out"].get("Ok",{}).get("answer","refuse")
        state="protected" if "Ok" in r["out"] else "rejected"
        elapsed=0
    else:
        text=(r["response"] or "").strip()
        if r["arm"]=="joint":
            lines=text.splitlines()
            y=lines[-1].strip().lower() if len(lines) in (1,3) else None
            text="\n".join(lines[:-1])
            if y not in ("true","false","unknown","refuse"):
                y=None
            state="direct"
        else:
            worker.stdin.write(encode(text)+b"\n")
            worker.stdin.flush()
            y=worker.stdout.readline().decode().strip()
            if y not in ("true","false","unknown","refuse"):
                raise ValueError("A1 worker")
            state="A1"
        elapsed=now()-t
    w=text.split()
    golden=c["words"]
    literal="".join(golden)
    numbers=delta=False
    if len(w)==6 and all(re.fullmatch(r"-?[0-9]{1,3}(?:\.[0-9]{1,6})?",s) for s in w[1::3]):
        a,b=map(Decimal,w[1::3])
        x,z=map(Decimal,golden[1::3])
        numbers=(a,b)==(x,z)
        delta=b-a==z-x
    return dict(y=y,state=state,bridge=elapsed,first=w[:3]==golden[:3],exact=w==golden,numbers=numbers,
                labels=w[::3]==golden[::3],delta=delta,edits=edits("".join(w),literal),chars=len(literal))


def translate(r,c):
    style=r["arm"] if r["arm"] not in ("compact","full","free") else "typed"
    t=now()
    y,state,p=score(r["response"] or "",style,c.get("scene"))
    if y=="refuse":
        state="declined"
    result=dict(y=y,state=state,bridge=now()-t,steps=p)
    if p and "ref" in c:
        scene=c["scene"]
        reverse=deepcopy(scene)
        rel=reverse["relationships"]
        for a,b in [("left","right"),("front","behind")]:
            rel[a],rel[b]=rel[b],rel[a]
        recolor=deepcopy(scene)
        obj=recolor["objects"][0]
        obj["color"]="red" if obj["color"]!="red" else "green"
        pairs=[(apply(p,s),apply((c["ref"],False),s)) for s in (reverse,recolor)]
        result["counter"]=[a==b for a,b in pairs if b is not None]
    return result


def rows(path):
    key=(path/"key").read_text()
    cases=read(path/"cases",key)
    native=read(path/"native",key)
    table=defaultdict(list)
    sessions={}
    def add(tag,r):
        name=r["case"]
        c=cases[name]
        panel=name.startswith("panel")
        gold=target(c) if panel else c["gold"]
        v=vision(r,c,w) if panel else translate(r,c)
        if r.get("error") or r.get("done_reason")=="length":
            v.update(y=None,state="failed")
            if panel:
                v.update(exact=False)
        family=c.get("family",c["group"])
        pop=("ordinary" if c["variant"]=="base" else "challenge") if panel else name.rstrip("0123456789")
        r.update(**v,ok=v["y"]==gold,covered=v["y"] not in (None,"refuse"),gold=gold,
                 family=family,total=r["ns"]+r.get("prep",0)+v["bridge"])
        table[".".join([pop,tag,r["arm"]])].append(r)
    with subprocess.Popen([BRIDGE],stdin=-1,stdout=-1) as w:
        for arm in ("fresh","fixed","reuse"):
            meta,rr=native[arm]
            sessions[arm]=meta
            for r in rr:
                add("native",r)
        for tag in BLOCKS:
            s=read(path/tag,key)
            log=(path/(tag+".log")).read_bytes()
            if digest(log)!=s["log"]:
                raise ValueError("log")
            sessions[tag]=s
            mode,k=tag.split("-")
            for j,(name,arm) in enumerate(tasks(tag)):
                r=read(path/f"{tag}-{j}",key)
                if (r["case"],r["arm"],r["input"])!=(name,arm,digest(encode(body(MODELS[k],mode,cases[name],arm)))):
                    raise ValueError("case binding")
                add(tag if j<len(tasks(tag))-2 or mode=="cpu" or k=="x" else tag+"-repeat",r)
    return cases,native["grammar"],table,sessions


def resources(rr):
    ns=sum(r["ns"] for r in rr)
    out=dict(window_s=ns/1e9,cpu_s=sum(r["cpu"] for r in rr),peak_MB=max(r["peak"] for r in rr)/1e6,
             rss_MB=max(r["ram"] for r in rr)/1e6)
    samples=[s for r in rr for s in r["samples"]]
    for field,j in [("power_mW",1),("util",4),("temp",5)]:
        out[field]=max((s[j] for s in samples if s[j]!=None),default=None)
    out["flags"]=sorted(set(s[6] for s in samples if s[6]!=None))
    out["min_free_MB"]=min(s[3] for s in samples)/1e6
    out["pkg_J"]=sum(r["pkg"] for r in rr) if all(r["pkg"] for r in rr) else None
    bounds=[(r["samples"][0][2],r["samples"][-1][2]) for r in rr]
    out["gpu_J"]=sum(b-a for a,b in bounds)/1000 if all(a!=None and b!=None and b>=a for a,b in bounds) else None
    out["zero_gpu"]=sum(a==b for a,b in bounds)
    if "vram" in rr[0]:
        out["vram_MB"]=max(r["vram"] for r in rr)/1e6
        out["request_bytes"]=sum(r["bytes"] for r in rr)
        for label in ("ttft","load_duration","prompt_eval_duration","eval_duration","total_duration"):
            vals=[r[label] for r in rr if r[label]!=None]
            out[label+"_ms"]=median(vals)/1e6 if vals else None
        for label in ("prompt_eval","eval"):
            tokens=sum(r[label+"_count"] or 0 for r in rr)
            elapsed=sum(r[label+"_duration"] or 0 for r in rr)
            out[label+"_tokens"]=tokens
            out[label+"_tps"]=tokens*1e9/elapsed if elapsed else None
    return out


def summarize(rr):
    n=len(rr)
    good=sum(r["ok"] for r in rr)
    costs=[r["total"]/1e6 for r in rr]
    issued=[r for r in rr if r["covered"]]
    out=dict(n=n,correct=good,coverage=len(issued),correct_issued=sum(r["ok"] for r in issued),
             states=Counter(r["state"] for r in rr),ms=median(costs),mean_ms=sum(costs)/n,
             bridge_us=median(r["bridge"] for r in rr)/1000,per_correct_ms=sum(costs)/good if good else None,
             throughput=n*1000/sum(costs),refusals=sum(r["y"]=="refuse" for r in rr),
             unknown=sum(r["y"]=="unknown" for r in rr))
    if "exact" in rr[0]:
        out.update({k:sum(r[k] for r in rr) for k in ("first","exact","numbers","delta","labels")})
        out.update(cer=sum(r["edits"] for r in rr)/sum(r["chars"] for r in rr),
                   correct_refusal=sum(r["ok"] and r["gold"]=="refuse" for r in rr),
                   unsafe=sum(r["covered"] and r["gold"]=="refuse" for r in rr))
    else:
        out.update(wrong_executed=sum(r["state"]=="executed" and not r["ok"] for r in rr),
                   tested=sum(bool(r.get("counter")) and r["ok"] for r in rr),
                   fragile=sum(False in r.get("counter",[]) and r["ok"] for r in rr))
    if "samples" in rr[0]:
        out["prep_us"]=median(r["prep"] for r in rr)/1000
        out.update(resources(rr))
        for label in ("pkg_J","gpu_J"):
            out[label+"_correct"]=out[label]/good if good and out[label]!=None else None
    return out


def contrast(i,a,b):
    lookup={r["case"]:r for r in b}
    groups=defaultdict(list)
    for x in a:
        y=lookup[x["case"]]
        if i==1:
            cov=lambda r:len((r["response"] or "").split())==6 and r["state"]!="failed"
            vals=[x["exact"],y["exact"],cov(x),cov(y),x["total"],y["total"]]
        else:
            vals=[x["ok"],y["ok"],x["covered"],y["covered"],x["total"],y["total"]]
        groups[x["family"]].append([*vals,1])
    z=np.array([np.sum(v,axis=0) for v in groups.values()],dtype=float)
    ix=np.random.default_rng(112042).integers(len(z),size=(20000,len(z)))
    def metric(v):
        h,j,k,l,t,u,n=v.T
        return np.column_stack([(h-j)/n,(k-l)/n,t/u])
    point=metric(z.sum(axis=0))
    lo,hi=np.quantile(metric(z[ix].sum(axis=1)),[.00625,.99375],axis=0)
    passed=lo[0]>=(.05 if i==3 else -.1) and lo[1]>=-.1 and z[:,2].sum()/len(a)>=.8
    if i!=3:
        passed=passed and hi[2]<(.5 if i==1 else .8)
    agreement=all((x["response"] or "").split()==(lookup[x["case"]]["response"] or "").split() for x in a) if i==1 else None
    return dict(n=len(a),groups=len(z),estimate=point[0].tolist(),low=lo.tolist(),high=hi.tolist(),
                agreement=agreement,passed=bool(passed and agreement is not False))


def review(path,action,case):
    cases,grammar,table,sessions=rows(path)
    if action=="trace":
        c=cases[case]
        print(c.get("q",c.get("variant")))
        for k,rr in table.items():
            for r in rr:
                if r["case"]==case:
                    print(k,json.dumps({j:r.get(j) for j in ("response","steps","state","y","gold","ok","total","ttft","vram","bridge")}))
        return
    comparisons=[("ordinary.gpu-g.ocr","ordinary.cpu-g.ocr"),("ordinary.native.fresh","ordinary.gpu-g.joint"),
                 ("scene.gpu-q.typed","scene.gpu-q.direct"),("scene.gpu-s.typed","scene.gpu-q.direct")]
    gates={f"H{i}":contrast(i,table[a][:] if i!=1 else [x for x in table[a] if int(x["case"][5:])<6],table[b])
           for i,(a,b) in enumerate(comparisons,1)}
    result={k:summarize(v) for k,v in sorted(table.items())}
    for tag in ("gpu-g","gpu-q","gpu-s"):
        for arm in ("typed","direct","program"):
            result[f"first16.{tag}.{arm}"]=summarize([r for r in table[f"scene.{tag}.{arm}"] if int(r["case"][5:])<16])
    native={}
    for k,v in sessions.items():
        if "warm" in v:
            native[k]={label:resources([v[label]]) for label in ("warm","idle")}
        else:
            native[k]=resources([v])
    supported=[(n,y) for n,y,t in grammar if n.startswith("scene") and y]
    base=dict(supported=len(supported),correct=sum(cases[n]["gold"]=={"true":"yes","false":"no"}[y] for n,y in supported),
              median_us=median(t for n,y,t in grammar if n.startswith("scene"))/1000)
    out=dict(gates=gates,arms=result,windows=native,grammar=base,manifest=digest(encode(cases)),key=(path/"key").read_text())
    atomic(path/"review.json",encode(out))
    for k,r in result.items():
        if action=="review" or k.startswith(("ordinary.","scene.")):
            print(k,r["correct"],r["coverage"],r["n"],round(r["ms"],2),r.get("exact",""))
    print(json.dumps(gates))
