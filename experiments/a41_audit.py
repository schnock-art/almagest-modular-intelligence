"""Reconstruct A4.1 decisions without using the online selectors or scoring reducer."""
from statistics import mean
from collections import Counter
import json
import sys

from a41_review import load
from m314_store import BASE,encode,atomic


def check(ok):
    if not ok:
        raise ValueError("audit mismatch")


def truth(r,x):
    def atom(a):
        left,right=x[a["left"]],x[a["right"]]
        return left<right or (not a["strict"] and left==right)
    tests=[atom(v) for v in (r["first"],r["second"]) if v]
    return int(any(tests) if r["either"] else all(tests))


def audit(path):
    blocks,(table,rules),_,_,ext=load(path)
    domain=[(0,0,0),(0,0,1),(0,1,0),(0,1,1),(0,1,2),(0,2,1),(1,0,0),
            (1,0,1),(1,0,2),(1,1,0),(1,2,0),(2,0,1),(2,1,0)]
    values=[[truth(r,v) for v in domain] for r in rules]
    check([sum(y*2**j for j,y in enumerate(row)) for row in values]==table)
    def fits(pairs):
        return [j for j,v in enumerate(values) if all(v[q]==y for q,y in pairs)]
    metrics=[]
    count=Counter()
    prior=[]
    for k,b in enumerate(blocks):
        check(b["seed"]==109000+k)
        losses=Counter()
        for case in b["active"]:
            ref=values[case["target"]]
            for p,x in case["paths"].items():
                rows=x["initial"].copy()
                check(x["start"]==fits(rows))
                for q,y,pre,post,*_ in x["path"]:
                    ids=fits(rows)
                    check(pre==len(ids)>1 and q not in {t[0] for t in rows} and y==ref[q])
                    if p=="counter":
                        scores=[abs(sum(2*values[j][i]-1 for j in ids)) for i in range(13)]
                        check(scores[q]==min(scores))
                    rows.append([q,y])
                    check(len(fits(rows))==post)
                final=fits(rows)
                check(final==x["ids"] and case["target"] in final)
                check(len(final)==1 or len(rows)==12)
                losses[p]+=len(rows)-2 if len(final)==1 else 11
                count["paths"]+=1
        h1=1-losses["counter"]/min(losses[p] for p in ["passive","random","rotate","stratified"])
        safe=valid=errors=bad=0
        for cell in b["cuts"][:3]:
            for v,ok,z,result in cell["tests"]:
                check(ok==(z<=0))
                predictions=[]
                for axis in range(3):
                    success=[x[axis] for x,y,_ in cell["rows"] if y]
                    failure=[x[axis] for x,y,_ in cell["rows"] if not y]
                    if min(success)>max(failure):
                        predictions.append(v[axis]>=min(success))
                    if max(success)<min(failure):
                        predictions.append(v[axis]<=max(success))
                check(result==bool(predictions and all(predictions)))
                valid+=ok
                safe+=ok and result
                bad+=not ok
                errors+=not ok and result
        count["contexts"]+=valid+bad
        h2=min(safe/valid,1-errors/bad)
        effects=[]
        for name,g in b["proof"]["groups"].items():
            raw=g["raw"]
            options=fits([(i,y) for i,y,*_ in raw])
            for mode,state in g["cases"].items():
                used=[]
                roots=set()
                clusters=set()
                for j,(i,y,r,o,s) in enumerate(raw):
                    if o!="observation":
                        continue
                    if mode=="false":
                        r=j
                    if mode=="absent" or (mode=="partial" and j%2):
                        r=None
                    if r is not None:
                        if r in roots:
                            continue
                        roots.add(r)
                    used.append((i,y))
                    clusters.add((i,s//4))
                ids=fits(used)
                eligible=len(ids)==1 and min(len(set(i for i,y in used)),len(roots),len(clusters))>=10
                check(ids==state["keep"] and eligible==(state["status"]=="supported"))
                if name=="independent" and mode=="explicit":
                    check(eligible and table[ids[0]]==b["proof"]["target"])
                count["panels"]+=1
                if name in ("duplicate","near","sensor","event","prediction","replay","multipath","narrow"):
                    def wrong(j):
                        return any(a!=(u<=v) for a,(u,v,_) in zip(values[j],domain,strict=True))
                    effects.append(int(bool(options) and wrong(options[0]))-int(eligible and wrong(ids[0])))
        h3=mean(effects)
        r=b["retain"]
        actual=table.index(r["target"])
        old=table.index(r["old"])
        results={}
        for chan,g in r["results"].items():
            unique={}
            for q,y in g["records"]:
                unique.setdefault(q,y)
            for p,x in g["arms"].items():
                check(len(x["kept"])==6)
                check(not (Counter(map(tuple,x["kept"]))-Counter(map(tuple,g["records"]))))
                pairs=x["kept"]+[[q,values[actual][q]] for q in r["future"]]
                check(x["ids"]==fits(pairs))
                if p in ("strategic","representative"):
                    expected=list(unique.items())
                    if p=="strategic":
                        expected.sort(key=lambda t:t[1]==values[old][t[0]])
                    check(list(map(tuple,x["kept"]))==expected[:6])
                if chan=="clean":
                    results[p]=int(x["ids"]==[actual])
                count["retained"]+=1
        h4=results["strategic"]-results["representative"]
        metrics.append([h1,h2,h3,h4])
        for g in b["histories"]["groups"].values():
            for x,y in [("clone","confirm"),("live_confirm","confirm"),("live_counter","counter")]:
                check(g[x]["path"]==g[y]["path"] and g[x]["ids"]==g[y]["ids"])
                count["matched"]+=1
        join=b["compose"]
        def execute(spec,x):
            i,j,op=spec
            a,b=truth(rules[i],x[:3]),truth(rules[j],x[1:])
            return max(a,b) if op else min(a,b)
        for p,arm in join["arms"].items():
            outcome=[execute(join["target"],q)==execute(arm["chosen"],q) for q in join["points"]]
            check(all(outcome[:48]) and sum(outcome[48:])==arm["score"])
            count["hierarchy"]+=27
        for env,arms in b["service"]["regimes"].items():
            for x in arms.values():
                if env!="noise":
                    check(not x["wrong"])
                count["service"]+=1
    out=dict(means=list(map(mean,zip(*metrics))),checks=count)
    atomic(path/"audit.json",encode(out))
    print(out)


if __name__=="__main__":
    audit(BASE/"a41"/str(int(sys.argv[1])))
