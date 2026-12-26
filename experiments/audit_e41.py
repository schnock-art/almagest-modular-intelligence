"""Reconstruct inclusion, costs and truth from saved inputs independently of the reducer."""
import json
from collections import Counter
from statistics import mean, median
import sys
from m314_store import BASE, atomic, encode


def require(test):
    if not test:
        raise ValueError("audit failed")


def audit(path):
    d=json.loads((path/"raw.json").read_bytes())
    report=json.loads((path/"review.json").read_bytes())
    require(len(d["q"])==26 and len(d["lives"])==260 and len(d["scenes"])==40)
    examples={}
    seen=set()
    result=Counter()
    for f,group in enumerate(d["q"]):
        require(len(group)==20)
        for i,r in enumerate(group):
            s=r["spec"]
            signature=encode(s)
            seen.add(signature)
            require(len(r["trace"])==3 and len(r["blocks"])==2)
            for t,m,ok in r["trace"]:
                require(ok and sum(m.values())<=t and m.keys()==s["calls"].keys())
            effects={}
            for k in s["calls"]:
                effects[k]=1-sum(x[k]/x["base"] for x in r["blocks"])/2
            a,b=sorted(effects,key=effects.get,reverse=True)[:2]
            if effects[a]>=.45 and effects[b]+.15<=effects[a]:
                result["resolved"]+=1
                if r["call"]:
                    result["called"]+=1
                    if r["call"]==a:
                        result["correct"]+=1
                    else:
                        examples["wrong_queue"]=20*f+i
            elif r["call"]:
                result["false"]+=1
    require(result==report["diagnosis"]["counts"])
    print("Unique queue descriptors",len(seen))
    for idx,x in enumerate(d["lives"]):
        require(idx==10*x["f"]+x["i"] and len(x["rows"])==24)
        r=d["q"][x["f"]][x["i"]]
        if not r["call"]:
            examples.setdefault("abstention",idx)
        for k,item in x["rules"].items():
            used=0
            failed=0
            pay=work=loss=0
            for (a,b,valid),(reason,_,enabled,_) in zip(x["rows"],item["actions"],strict=True):
                require(valid or not enabled)
                if reason=="trial":
                    used+=1
                    pay+=a[0]+a[1]
                    require(enabled==(valid and a[1]<=.95*a[0]))
                    if not enabled:
                        loss+=sum(a)
                        failed+=1
                work+=x["reuse"]*(b[1] if enabled else b[0])
            require(used==item["trials"]<=x["budget"] and failed==item["failed"])
            require(abs(pay-item["charged"])+abs(loss-item["wasted"])<.01)
            require(abs(work+pay+item["ns"]-item["total"])<.01)
        choice=x["rules"]["information"]
        ratio=choice["total"]/x["rules"]["never"]["total"]
        for k,test in [("loss",ratio>1.15),("win",ratio<.85),("decline",not choice["trials"]),
                       ("rejected",choice["failed"]>0)]:
            if test:
                examples.setdefault(k,idx)
    scenes={}
    origins=set()
    for group in d["scenes"]:
        require(len(group)==26)
        for r in group:
            s=r["s"]
            a,c,origin=r["first"]
            origins.add(origin)
            require((origin==r["second"][2])==s["duplicate"])
            natural=s["kind"] in ("stable","duplicate","conflict")
            displayed=s["one"][1]>250 and s["one"][1]-s["one"][0]>=100
            require((str(displayed).lower()==s["truth"])==natural)
            require(str(s["two"][1]>250).lower()==s["truth"] or s["kind"]=="conflict")
            z=scenes.setdefault(s["kind"],Counter())
            z["n"]+=1
            z["unknown"]+=int(a=="unknown")
            z["new"]+=int(not s["duplicate"] and r["second"][0]!=a)
            if a not in ("unknown",s["truth"]):
                z["wrong"]+=1
                if c>=80:
                    z["confident_wrong"]+=1
                    z["confident_wrong_ns"]+=r["cost"][0]
    require(len(origins)==1040)
    windows=d["windows"]
    require(len(windows)==58 and all(w["ns"]>=100000000 and w["hi"]>w["lo"] for w in windows.values()))
    detail=dict(unique_descriptors=len(seen),examples=examples,scenes=scenes,peak=[max(w["peak"][i] for w in windows.values())
                for i in (0,1)],overlap=median((a+b)/t for t,a,b in d["parallel"]))
    from e41_review.sensitivity import sensitivity
    from e41_review import local
    detail["exploratory"]=sensitivity(d,local)
    print(detail["exploratory"])
    atomic(path/"audit.json",encode(detail))


if __name__=="__main__":
    audit(BASE/"e41"/str(int(sys.argv[1])))
