"""Paired cluster reduction. All counterfactual costs here are replay estimates."""
import json
import math
from statistics import median, mean
import numpy as np
from m314_store import read, atomic, digest, encode
from e41_online import RULES, PROFILES



def ci(x,y=None,primary=False):
    a=np.array(x,dtype=float)
    b=np.ones_like(a) if y is None else np.array(y,dtype=float)
    idx=np.random.default_rng(87117).integers(0,len(a),(4000,len(a)))
    alpha=.00625 if primary else .025
    sums=b[idx].sum(axis=1)
    vals=a[idx].sum(axis=1)[sums>0]/sums[sums>0]
    return [round(float(v),5) for v in [a.sum()/b.sum(),*np.quantile(vals,[alpha,1-alpha])]]


def local(r):
    omit={k:mean(1-b[k]/b["base"] for b in r["blocks"]) for k in r["rank"]}
    order=sorted(omit,key=omit.get,reverse=True)
    high,low=order[:2]
    ref=high if omit[high]>=.45 and omit[high]-omit[low]>=.15 else None
    return ref,order,omit


def diagnostic(q):
    rows=[]
    for group in q:
        part=[]
        for r in group:
            ref,order,omit=local(r)
            top=r["rank"][0]
            b,c=r["blocks"]
            call=r["call"]
            part.append(dict(resolved=bool(ref),called=bool(ref and call),correct=bool(ref and call==ref),
                        false=bool(call and not ref),mrr=1/(1+order.index(top)),
                        brier=(r["support"]-int(top==order[0]))**2,
                        lost=max(0,omit[order[0]]-omit[call])/2 if call else 0,
                        monitor=median(t[0] for t in r["trace"])/mean([b["base"],c["base"]])-1,
                        **{k:bool(ref and v==ref) for k,v in r["controls"].items()}))
        rows.append(part)
    def values(k):
        return np.array([sum(r[k] for r in group) for group in rows])
    resolved=values("resolved")
    return dict(counts={k:int(values(k).sum()) for k in ("resolved","called","correct","false")},
             accuracy=ci(values("correct"),values("called"),True),coverage=ci(values("called"),resolved),
             false_call=ci(values("false"),20-resolved),
             controls={k:ci(values(k),resolved) for k in q[0][0]["controls"]},
             mrr=ci(values("mrr")/20),brier=ci(values("brier")/20),
             ideal_lost=ci(values("lost")/20),
             median_monitor=median(r["monitor"] for g in rows for r in g),
             decision_us=median(r["decision_ns"] for g in q for r in g)/1000)


def cluster(values):
    return np.array(values).reshape(26,10).mean(axis=1)


def temporal(lives):
    out={}
    errors={}
    for p in PROFILES:
        rates=[]
        delays=[]
        alarms=quiet=stable=0
        tail=[]
        for x in lives:
            item=x["profiles"][p]
            onset=x["onset"]
            marks=item["alarms"]
            err=[abs(pred/actual[0]-1) for pred,(_,actual,_) in zip(item["pred"],x["rows"],strict=True)]
            tail.extend(err)
            rates.append(mean(err))
            alarms+=len(marks)
            quiet+=sum(t<(onset or 24) for t in marks)
            if onset is None:
                stable+=len(marks)
            else:
                delays.append(next((t-onset for t in marks if onset<=t<onset+4),None))
        errors[p]=cluster(rates)
        hits=[d for d in delays if d is not None]
        out[p]=dict(error=ci(errors[p]),p95=float(np.quantile(tail,.95)),worst=max(tail),
                    missed=len(delays)-len(hits),delay=mean(hits) if hits else None,
                    pre_or_stable=quiet,stable_rate=stable/(26*24),updates=alarms,
                    us=median(x["profiles"][p]["ns"] for x in lives)/1000)
    out["primary"]=ci(errors["frozen"]-errors["adaptive"],primary=True)
    return out


def economics(lives):
    out={}
    for p in RULES:
        items=[x["rules"][p] for x in lives]
        saving=[]
        regret=[]
        for x,r in zip(lives,items):
            baseline=x["rules"]["never"]["total"]
            oracle=sum(min(a) if valid else a[0] for _,a,valid in x["rows"])*x["reuse"]
            saving.append(1-r["total"]/baseline)
            regret.append((r["total"]-oracle)/baseline)
        out[p]=dict(saving=ci(cluster(saving),primary=p=="information"),regret=mean(regret),
                    p05=float(np.quantile(saving,.05)),worst=min(saving),
                    trials=sum(r["trials"] for r in items),failed=sum(r["failed"] for r in items),
                    incorrect=sum(r["wrong"] for r in items),
                    paid_s=sum(r["charged"] for r in items)/1e9,wasted_s=sum(r["wasted"] for r in items)/1e9,
                    seconds=sum(r["total"] for r in items)/1e9,us=median(r["ns"] for r in items)/1000,
                    cheaper_than_never=sum(s>0 for s in saving))
    out["no_search_best"]=sum(min(RULES,key=lambda k:x["rules"][k]["total"])=="never" for x in lives)
    return out


def vision(d):
    from e41_scene import POLICIES, play
    out={}
    metrics={}
    for p in POLICIES:
        groups=[]
        for g in d["scenes"]:
            group=[]
            for r in g:
                a,more=play(r,p,d["price"])
                ok=a==r["s"]["truth"]
                wrong=not ok and a!="unknown"
                group.append([ok,wrong,1+more,(r["cost"][0]+more*r["cost"][1])/1e6])
            groups.append(group)
        z=np.array(groups)
        metrics[p]=z.mean(axis=1)
        m=metrics[p]
        w=d["windows"][p]
        out[p]=dict(correct=int(z[:,:,0].sum()),wrong=int(z[:,:,1].sum()),looks=int(z[:,:,2].sum()),
                    accuracy=ci(m[:,0]),error=ci(m[:,1]),ms=mean(m[:,3]),
                    live_correct=w["correct"],live_ms=w["ns"]/w["n"]/1e6,
                    joules_correct=energy(w)/w["correct"] if w["correct"] and energy(w) else None)
    delta=metrics["always"]-metrics["priced"]
    out["primary"]=ci(delta[:,2],primary=True)
    out["correct_loss"]=ci(delta[:,0])
    out["wrong_increase"]=ci(-delta[:,1])
    return out


def energy(w):
    return (w["hi"]-w["lo"])*3.6e-9 if w["hi"]>w["lo"] else None

def physical(d):
    out=[]
    for f,g in enumerate(d["q"]):
        cells=[]
        for a in range(2):
            w=d["windows"][f"{f}-{a}"]
            cells.append([w["ns"]/w["n"]/1e6,w["cpu_s"]*1000/w["n"],
                          energy(w)/w["n"] if energy(w) else None])
        out.append(dict(f=f,op=next(iter(g[12]["spec"]["calls"])),alt=g[12]["spec"]["alt"],
                        base=cells[0],candidate=cells[1]))
    return out


def interventions(q):
    errors=[]
    pay=[]
    for group in q:
        for r in group:
            if r["spec"]["alt"]=="dropped":
                continue
            b,c=r["blocks"]
            errors.append(abs(b["alt"]/b["base"]-c["alt"]/c["base"]))
            if b["alt"]<.95*b["base"] and c["alt"]<.95*c["base"]:
                cost=b["base"]+b["alt"]
                pay.append(abs(math.floor(cost/(b["base"]-b["alt"]))-
                               math.floor(cost/(c["base"]-c["alt"]))))
    return dict(n=len(errors),median_error=median(errors),p95=float(np.quantile(errors,.95)),
                worst=max(errors),both=len(pay),median_pay_error=median(pay),max_pay_error=max(pay))


def report(path,action,index):
    blob=(path/"raw.json").read_bytes()
    d=json.loads(blob)
    key=digest(encode(d["meta"]))
    for name,expected in [("lives",d["lives"]),("price",d["price"]),("parallel",d["parallel"]),
                          ("physical",d["windows"]),*[(f"q{i}",v) for i,v in enumerate(d["q"])],
                          *[(f"s{i}",v) for i,v in enumerate(d["scenes"])]]:
        if read(path/(name+".bin"),key+name)!=expected:
            raise ValueError(name)
    if action=="review":
        result=dict(hash=digest(blob),diagnosis=diagnostic(d["q"]),drift=temporal(d["lives"]),
                    economics=economics(d["lives"]),vision=vision(d),physical=physical(d),
                    intervention=interventions(d["q"]))
        atomic(path/"review.json",json.dumps(result,indent=2,allow_nan=False).encode()+b"\n")
        print(json.dumps(dict(accuracy=result["diagnosis"]["accuracy"],drift=result["drift"]["primary"],
                              information=result["economics"]["information"]["saving"],
                              looks=result["vision"]["primary"])))
        return
    if action=="inspect" and 260<=index<520:
        raw=d["q"][index//20][index%20]
        print(json.dumps(dict(queue=index,observation=raw,reference=local(raw))))
        return
    if not 0<=index<len(d["lives"]):
        raise ValueError("index 0..259")
    x=d["lives"][index]
    r=d["q"][x["f"]][x["i"]]
    rule=x["rules"]["information"]
    if action=="inspect":
        second=d["q"][x["f"]][x["i"]+10]
        errors=[abs(a[0]/pred-1) for (_,a,_),pred in zip(x["rows"],x["profiles"]["adaptive"]["pred"])]
        result=dict(paired_queue=dict(call=second["call"],reference=local(second)[0],
                    shares=second["shares"]),initial=r["shares"],recent_abs_residual=errors[-4:],call=r["call"],support=r["support"],reference=local(r)[0],
                    adaptive=x["profiles"]["adaptive"],actual_ns=[a[0] for _,a,_ in x["rows"]],
                    forecast_jobs=x["forecast"],uncertainty=x["uncertainty"],budget=x["budget"])
    else:
        result=dict(alternative=r["spec"]["alt"],estimated_trial_jobs=2,
                    uncertainty=x["uncertainty"],forecast_jobs=x["forecast"],
                    held_out_net_ns=x["rules"]["never"]["total"]-rule["total"],
                    history_fields=["reason","expected gross jobs","use alternative","drift"],
                    **rule,never_ns=x["rules"]["never"]["total"])
    print(json.dumps(result))
