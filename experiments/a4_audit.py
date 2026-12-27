"""Independent truth tables, common stopping and accounting from archived checkpoints."""
from statistics import mean,median
import json
import sys
from m314_store import atomic,BASE,encode
from a4_tasks import ORDERS,tasks,attack,misleading
from a4_review import load


def check(ok):
    if not ok:
        raise ValueError("independent A4 check failed")


def predict(rule,v):
    def truth(atom):
        a,b=v[atom["left"]],v[atom["right"]]
        return b>a or (not atom["strict"] and a==b)
    vals=[truth(a) for a in [rule["first"],rule["second"]] if a]
    return any(vals) if rule["either"] else all(vals)


def compatible(space,examples):
    return [i for i,r in enumerate(space) if all(predict(r,v)==y for v,y in examples)]


def audit(path):
    blocks,ext,energy,space=load(path)
    signatures=[tuple(predict(r,x) for x in ORDERS) for r in space]
    check(len(set(signatures))==len(space)==116)
    metrics=[]
    h5={}
    released=matches=shadow=total=selected=naive=reject=0
    summary_repairs=0
    for b in blocks:
        accepted=ranked=0
        for k,d in enumerate(b["families"]):
            episodes,qs,truth,canonical=tasks(b["seed"],k)
            r=d["fit"]["record"]
            learn=[(e["input"]["values"],e["outcome"]) for e in episodes]
            chosen=compatible(space,learn[:28])[0]
            surviving=compatible(space,learn)
            check(surviving==r["surviving"] and space[chosen]==r["candidate"])
            check(d["safe"]==(surviving==[chosen]))
            check(len(r["roots"])==38 and len(r["train"])==28 and len(r["validation"])==10)
            check(len(d["refusals"])==7)
            reject+=7
            for j,(q,y,x) in enumerate(zip(qs,truth,canonical,strict=True)):
                normalized=[0]*3
                for pos,v,u in zip(q["slots"],q["values"],q["units"],strict=True):
                    normalized[pos]=v*{"cm":10,"s":1000}.get(u,1)
                check(predict(space[chosen],normalized)==d["outputs"][j])
                # Confirm the label against every consistent program if determined.
                if len(surviving)==1:
                    check(predict(space[surviving[0]],normalized)==y)
                def order(v):
                    return [sum(a<b for a in v) for b in v]
                votes=[z for v,z in learn if order(v)==order(x)]
                if not votes:
                    near=sorted(learn,key=lambda obs:sum(abs(a-b) for a,b in zip(x,obs[0],strict=True)))
                    votes=[z for _,z in near[:3]]
                check(d["ranked"][j]==(sum(votes)>len(votes)/2))
                ranked+=int(d["ranked"][j]==y)
                accepted+=int(d["safe"] and d["outputs"][j]==y)
                matches+=int(d["ranked"][j]==y and d["safe"])
                shadow+=int(d["outputs"][j]==y)
                total+=1
        released+=accepted
        bad=[]
        for kind,pair in b["attacks"].items():
            if kind=="observed":
                continue
            labels=[]
            for j,f in enumerate(pair):
                r=f["record"]
                check(len(r["excluded"])==(0 if j else 12))
                labels.append(int(r["status"]=="validated" and any(predict(r["candidate"],x)!=(x[0]<=x[1]) for x in ORDERS)))
            bad.append(labels[1]-labels[0])
        timing=b["life"]["240"]
        metrics.append([accepted/288,(accepted-ranked)/288,1-median(timing["semantic"])/median(timing["compiled"]),mean(bad)])
        old=b["revision"]["initial"]["record"]
        repaired=[j for j in old["surviving"] if predict(space[j],[2,2,0]) and predict(space[j],[8,8,7])]
        check(repaired==b["revision"]["revision"]["record"]["surviving"])
        summary_repairs+=int(bool(repaired))
        for p,row in b["active"]["restricted"].items():
            seen=[(e["input"]["values"],e["outcome"]) for e in misleading(b["seed"])]
            stop=None
            train=seen[:16]
            for t,(q,pred,y,count,status) in enumerate(row["path"]):
                chosen=compatible(space,train)[0]
                check(pred==predict(space[chosen],q) and y==(q[0]<=q[1]))
                if p!="repeat":
                    train.append((q,y))
                keep=compatible(space,train+seen[16:])
                check(len(keep)==count)
                if len(keep)==1 and stop is None:
                    stop=t
            check(sum(predict(row["final"],x)!=(x[0]<=x[1]) for x in ORDERS)==row["errors"])
            ns=row["ns"] if stop is None else row["costs"][stop]
            h5.setdefault(p,[]).append((stop is not None,stop+1 if stop is not None else len(row["path"]),ns))
    check(ext["correct"]==sum(x==y for x,y in zip(ext["truth"],ext["answers"],strict=True)))
    out=dict(means=list(map(mean,zip(*metrics))),released=released,all_queries=total,
             ranked_correct_on_release=matches,shadow_correct=shadow,refusals=reject,summary_updates=summary_repairs,
             equal_stop={p:[sum(t[0] for t in rows),mean(t[1] for t in rows),median(t[2] for t in rows)]
                         for p,rows in h5.items()})
    atomic(path/"audit.json",encode(out))
    print(out)


if __name__=="__main__":
    audit(BASE/"a4"/str(int(sys.argv[1])))
