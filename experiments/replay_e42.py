"""Exploratory replay. No changes to frozen outcomes or live inference."""
from statistics import median
from time import perf_counter_ns as now
import json
import sys
from e42 import STUDY,encode,digest
from e42_bridge import apply,decode,compile_request
from e42_review import rows


def time_us(f,n=200):
    t=now()
    for _ in range(n):
        f()
    return (now()-t)/n/1000


def replay(path):
    cases,_,table,_=rows(path)
    out={}
    for k in "gsq":
        tag=f".gpu-{k}."
        by=lambda pop,arm:{r["case"]:r for r in table[pop+tag+arm]}
        direct=by("word","number")
        expr=by("word","math")
        repeat=table["scene.gpu-"+k+"-repeat.typed"]
        controls=by("control","typed")
        source=controls["control0"]
        c=cases["control0"]
        def key(name):
            v=cases[name]
            return digest(encode([source["model"],"typed",v["q"],v["scene"]]))
        cache={key("control0"):source["y"]}
        if key("control6") in cache or key("control1") in cache:
            raise ValueError("changed input hit")
        result=dict(exact_lookup_us=time_us(lambda:cache.get(key("control0"))),
                    repeat_ms=[round(r["total"]/1e6,3) for r in repeat],
                    stable=repeat[0]["response"]==repeat[1]["response"],
                    expression_only=sum(r["ok"] and not direct[n]["ok"] for n,r in expr.items()),
                    direct_only=sum(r["ok"] and not expr[n]["ok"] for n,r in direct.items()))
        p=source["steps"]
        if p and source["ok"]:
            # Known study template, recheck operation and noun before rebinding.
            def guarded(name):
                v=cases[name]
                if v["q"]!=c["q"] or p!=compile_request(dict(op="count",a="cube",b=""),"typed"):
                    return None
                return apply(p,v["scene"])
            result.update(rebind_us=time_us(lambda:guarded("control6")),
                          rebind_correct=sum(guarded("control"+str(i))==cases["control"+str(i)]["gold"] for i in (6,12)),
                          paraphrase_miss=guarded("control1") is None)
        samples=[]
        for name,r in by("scene","typed").items():
            if not r["steps"] or r["state"]!="executed":
                continue
            parse=lambda:decode(r["response"],["op","a","b"])
            obj=parse()
            samples.append([time_us(parse),time_us(lambda:compile_request(obj,"typed")),
                            time_us(lambda:apply(r["steps"],cases[name]["scene"]))])
        result["successful_stage_us"]=[round(median(v),3) for v in zip(*samples)]
        result["successful_n"]=len(samples)
        result["refusals"]={arm:sum(r["ok"] and r["gold"]=="refuse" for r in by("control",arm).values())
                            for arm in ("direct","typed","program")}
        out[k]=result
    print(json.dumps(out,indent=2))


if __name__=="__main__":
    replay(STUDY/str(int(sys.argv[1])))
