"""Held-out paired whole-job contrasts. Never imported by calibration."""
import json
import math
from statistics import mean, median
from m314_store import atomic, digest, encode, read
from e4_jobs import NAMES, counts, options
from e4_looks import POLICIES, SCENES


def joules(r):
    return (r["hi"]-r["lo"])*3.6e-9 if r["lo"] and r["hi"]>r["lo"] else None


def point(values):
    return dict(median=median(values),low=min(values),high=max(values),wins=sum(v>0 for v in values))


def crossover(cost,delta):
    return math.floor(cost/delta)+1 if delta>0 else None


def score(name,d,rows):
    stages=counts(name,True)
    arms=options(name)
    for r in rows:
        if set(r)!={"base","trace",*arms,*("omit-"+s for s in stages)}:
            raise ValueError("missing cell")
        for k,x in r.items():
            if x["ok"]==(k=="corrupt") or x["ns"]<=0:
                raise ValueError("invalid outcome")
        if set(r["trace"]["stages"])!=set(stages):
            raise ValueError("trace")
    def gains(k):
        return [(r["base"]["ns"]-r[k]["ns"])/r["base"]["ns"] for r in rows]
    omit={s:point(gains("omit-"+s)) for s in stages}
    rank=sorted(stages,key=lambda s:omit[s]["median"],reverse=True)
    a,b=[omit[s]["median"] for s in rank[:2]]
    ref=rank[0] if a>=.45 and a-b>=.15 else None
    base=median(r["base"]["ns"] for r in rows)
    alts={}
    for k in arms:
        if k=="corrupt":
            continue
        gain=point(gains(k))
        saved=median(r["base"]["ns"]-r[k]["ns"] for r in rows)
        pred=d["forecasts"][k]
        cost=d["investment_ns"]
        net={str(h):h*saved-cost for h in (1,100,1000)}
        alts[k]=dict(actual=gain,predicted=pred["gain"],saved_ns=saved,
                     error=abs(gain["median"]-pred["gain"]),
                     predicted_payback=crossover(cost,pred["saved_ns"]),
                     payback=crossover(cost,saved),net_ns=net,
                     retain=gain["median"]>=.05 and gain["wins"]>=6 and net["100"]>0)
    pick=d["invest"]
    actual=alts[pick]["actual"]["median"] if pick else 0
    traced={s:median(r["trace"]["stages"][s] for r in rows) for s in stages}
    nested={k:median(r["trace"]["nested"][k] for r in rows) for k in rows[0]["trace"]["nested"]}
    return dict(diagnosis=d,reference=ref,rank=rank,omission=omit,
                half_error=abs(d["half_gain"]-omit[d["rank"][0]]["median"]/2),
                monitor=point([-x for x in gains("trace")]),baseline_ns=base,
                jobs_per_s=1e9/base,stages_ns=traced,nested=nested,
                options=alts,regret=max([0]+[v["actual"]["median"] for v in alts.values()])-actual,
                decision=pick if pick and alts[pick]["retain"] else None)


def evidence(blocks):
    result={}
    for p in POLICIES:
        rows=[b["looks"][p] for b in blocks]
        scenes=rows[0]["scenes"]
        if set(scenes)!=set(SCENES) or any(r["scenes"]!=scenes for r in rows):
            raise ValueError("unstable scenes")
        correct=sum(s["correct"] for s in scenes.values())
        coverage=sum(s["answer"]!="unknown" for s in scenes.values())
        energies=[joules(r) for r in rows]
        result[p]=dict(correct=correct,answered=coverage,wrong=coverage-correct,
                       observations=sum(len(s["sources"]) for s in scenes.values()),
                       ns=median(r["ns"] for r in rows),
                       j_per_correct=median(energies)/correct if correct and all(energies) else None,
                       outcomes={k:s["answer"] for k,s in scenes.items()})
    return result


def aggregate(cases):
    allrows=list(cases.values())
    resolved=[x for x in allrows if x["reference"]]
    calls=[x for x in resolved if x["diagnosis"]["call"]]
    controls={k:sum(x["diagnosis"]["controls"][k]==x["reference"] for x in resolved)
              for k in allrows[0]["diagnosis"]["controls"]}
    errors=[o["error"] for x in allrows for k,o in x["options"].items() if k!="repeat"]
    return dict(resolved=len(resolved),calls=len(calls),
                correct=sum(x["diagnosis"]["call"]==x["reference"] for x in calls),
                unresolved_calls=sum(bool(x["diagnosis"]["call"]) and not x["reference"] for x in allrows),
                controls=controls,alternative_count=len(errors),mae_median=median(errors),
                half_error=median(x["half_error"] for x in allrows),
                mrr=mean(1/(1+x["rank"].index(x["diagnosis"]["rank"][0])) for x in allrows),
                brier=mean((x["diagnosis"]["support"]-int(x["diagnosis"]["rank"][0]==x["rank"][0]))**2 for x in allrows),
                median_regret=median(x["regret"] for x in allrows),
                median_monitor=median(x["monitor"]["median"] for x in allrows),
                charged_net_100_ns=sum((x["options"][x["diagnosis"]["invest"]]["saved_ns"]*100
                    if x["diagnosis"]["invest"] else 0)-x["diagnosis"]["investment_ns"] for x in allrows))


def reduce(data):
    blocks=data["blocks"]
    if len(blocks)!=10 or digest(encode(blocks[:3]))!=data["calibration"]:
        raise ValueError("calibration mismatch")
    cases={n:score(n,data["decisions"][n],[b[n] for b in blocks[3:]]) for n in NAMES}
    for name,case in cases.items():
        case["physical"]={}
        for k in data["windows"][0][name] if data["windows"] else []:
            rows=[b[name][k] for b in data["windows"]]
            if len(rows)!=3 or min(r["ns"] for r in rows)<120_000_000:
                raise ValueError("physical windows")
            case["physical"][k]=dict(ns=median(r["ns"]/r["jobs"] for r in rows),
                cpu_ms=median(r["cpu_s"]*1000/r["jobs"] for r in rows),
                joules=median(joules(r)/r["jobs"] for r in rows) if all(map(joules,rows)) else None,
                peaks=[max(r["peak"][i] for r in rows) for i in (0,1)])
    return dict(summary=aggregate(cases),cases=cases,looks=evidence(blocks[3:]),
                startup_ns=data["setup_ns"],allocations=data.get("allocations",[]))


def report(path,action,case):
    raw=(path/"raw.json").read_bytes()
    data=json.loads(raw)
    key=digest(encode(data["meta"]))
    for i,r in enumerate(data["blocks"]):
        if read(path/f"{i}.bin",key+str(i))!=r:
            raise ValueError("block mismatch")
    for i,w in enumerate(data["windows"]):
        if read(path/f"meter-{i}.bin",key+"meter"+str(i))!=w:
            raise ValueError("window mismatch")
    if any(data[k]!=v for k,v in read(path/"decision.bin",key).items()):
        raise ValueError("decision mismatch")
    result=reduce(data)
    result["raw_sha256"]=digest(raw)
    if action=="review":
        atomic(path/"review.json",encode(result))
        print(json.dumps(result["summary"],indent=2))
    elif action=="invest":
        picks=[(x["options"][x["decision"]]["net_ns"]["100"]/1e6,n,x["decision"])
               for n,x in result["cases"].items() if x["decision"]]
        print("Held-out supported alternatives by net ms at 100 jobs. No deployment.")
        for benefit,n,k in sorted(picks,reverse=True):
            print(f"{n:14} {k:20} {benefit:9.2f}")
        if not picks:
            print("Abstain")
    else:
        print(json.dumps(result["looks"] if case=="looks" else
                         result["cases"][case] if case else result["summary"],indent=2))
