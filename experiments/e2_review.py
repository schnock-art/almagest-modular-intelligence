"""Independent reconstruction and scoring of E2 block records. No worker imports."""
import json
import math
import random
import sys
from pathlib import Path
from statistics import median as med, mean

ARMS = "off repeat full fixed batch static cache analytical1 analytical5 adaptive1 adaptive5".split()
HIST = [range(4), range(4,36), range(36,84), range(84,132)]
N = [8192]*4 + [1024]*32 + [4096,512,64,2,8192,1024,128,4]*6 + [512]*48
COLD = {0,4,*range(36,44),84,100}
TOTAL = sum(N)*16


def require(ok):
    if not ok:
        raise ValueError("invalid E2 record")


def verify(blocks):
    require(len(blocks)==16)
    for b, block in enumerate(blocks):
        order = ARMS.copy()
        random.Random(52000+b).shuffle(order)
        require(list(block)==order)
        for a,r in block.items():
            require(0 < r["lo"] < r["hi"] and r["rss"] > 0 and r["cpu"] >= 0)
            require(len(r["times"])==16 and len(r["rows"])==132)
            require(all(len(t)==4 and min(t)>0 for t in r["times"]))
            require(0 < sum(map(sum,r["times"])) <= r["wall"] <= r["elapsed"])
            for h,indices in enumerate(HIST):
                state = {}
                seed = 52000+97*b
                for i in indices:
                    row = r["rows"][i]
                    key = (i%8 if h==2 else int(i>=100))
                    prev, due, stable, age, samples = state.get(key,(None,0,False,0,0))
                    p = row["forecast"]
                    require(row["wall"] > 0 and (prev is None)==(p is None))
                    if p:
                        require(math.isclose(prev,p["ns"]) and p["age"]==age
                                and p["observations"]==samples)
                    watched = a not in ("off","repeat") and due==0
                    step = dict(full=1,fixed=16).get(a)
                    if a.startswith("analytical") and prev is not None:
                        budget = .01 if a.endswith("1") else .05
                        step = min(65536,max(1,math.ceil(270/(budget*prev)))) if prev else 65536
                    require(row["events"]==(math.ceil(N[i]/step) if step else 0))
                    require(row["calibration"]==(watched and (prev is None or
                            (a.startswith("adaptive") and not stable))))
                    require((row["measured"] is not None)==watched)
                    if watched:
                        value = row["measured"]/N[i]
                        require(0 <= row["measured"] <= row["wall"]+100)
                        require(row["alarm"]==(prev is not None and value>1.5*prev))
                        stable = prev is not None and .5*prev<=value<=1.5*prev
                        due = 0
                        if a=="cache":
                            due = 999
                        if a=="static":
                            due = 3 if h==0 or (h==2 and i%4==0) else 1
                        if a.startswith("adaptive") and stable:
                            seed = (1664525*seed+1013904223)%2**32
                            due = seed//(2**(30 if a.endswith("1") else 31))
                        state[key] = value,due,stable,0,samples+1
                    else:
                        require(not row["alarm"])
                        state[key] = prev,max(0,due-1),stable,age+1,samples


def interval(values):
    v = sorted(values)
    return med(v),v[3],v[12]


def pct(a,b):
    return 100*(a/b-1)


def output(*args):
    print(",".join(f"{x:.6g}" if isinstance(x,float) else str(x) for x in args))


def score(blocks):
    truth = [med(b["off"]["rows"][i]["wall"] for b in blocks)/n for i,n in enumerate(N)]
    eligible = []
    output(*("arm ms cpu_ms J J_success rss_max bytes overhead low high over_budget_blocks "
             "batch_pct event_pct cold_delta_ns refresh_delta_ns lookup_ns init_update_ns "
             "detect4 misses median_delay false_pct pass sustained_prefix "
             "scalar_med scalar_p90 m1_med m1_p90 mix_med mix_p90 change_med change_p90 coverage_min").split())
    for a in ARMS:
        records = [b[a] for b in blocks]
        rows = [r["rows"] for r in records]
        errors = []
        coverage = []
        for indices in HIST:
            pairs = [(rr[i]["forecast"],truth[i]) for rr in rows for i in indices if i not in COLD]
            err = sorted(abs(pct(p["ns"],target)) for p,target in pairs if p)
            errors.extend([med(err),err[math.ceil(.9*len(err))-1]] if err else [None,None])
            coverage.append(len(err)/len(pairs))
        alarms = [next((j for j in range(16) if rr[116+j]["alarm"]),None) for rr in rows]
        hits = [d for d in alarms if d is not None]
        timely = sum(d<4 for d in hits)
        stable = [r for rr in rows for i,r in enumerate(rr) if i not in COLD and i<116 and r["forecast"]]
        false = 100*mean(r["alarm"] for r in stable) if stable else None
        diffs = [pct(b[a]["wall"],b["off"]["wall"]) for b in blocks]
        budget = 1 if a.endswith("1") else 5
        passed = (min(coverage)>=.95 and max(errors[::2])<=20 and max(errors[1::2])<=50
                  and timely>=14 and false<=10 and med(diffs)<=budget)
        if passed:
            eligible.append(a)
        def extra(cold):
            costs = [rr[i]["wall"]-truth[i]*N[i] for rr in rows for i in range(132)
                     if rr[i]["calibration"] and (i in COLD)==cold]
            return med(costs) if costs else None
        prefix = []
        for end in range(5,37):
            prefix.append(med(sum(b[a]["rows"][j]["wall"]-b["batch"]["rows"][j]["wall"]
                                  for j in range(4,end)) for b in blocks))
        crossing = next((j+1 for j in range(32) if max(prefix[j:])<0),None)
        energy = med((r["hi"]-r["lo"])*3.6e-9 for r in records)
        output(a,med(r["wall"] for r in records)/1e6,mean(r["cpu"] for r in records)/1e6,
               energy,energy/TOTAL,max(r["rss"] for r in records),records[0]["diag"][2],
               *interval(diffs),sum(d>budget for d in diffs),
               100*mean(r["measured"] is not None for rr in rows for r in rr),
               100*sum(r["events"] for rr in rows for r in rr)/TOTAL,
               extra(True),extra(False),*(med(r["diag"][j] for r in records)/50000 for j in range(2)),
               timely,16-len(hits),med(hits) if hits else None,false,passed,crossing,*errors,min(coverage))
    candidates = [a for a in eligible if not a.startswith("adaptive")]
    if candidates:
        best = min(candidates,key=lambda a:med(b[a]["wall"] for b in blocks))
        for a in ["adaptive1","adaptive5"]:
            print(best,a,interval([-pct(b[a]["wall"],b[best]["wall"]) for b in blocks]),file=sys.stderr)
    for h in HIST:
        print("event ns", med(sum(b["full"]["rows"][j]["wall"]-b["off"]["rows"][j]["wall"]
                                  for j in h)/sum(N[j] for j in h) for b in blocks),file=sys.stderr)


if __name__=="__main__":
    blocks = json.loads(Path(sys.argv[1]).read_bytes())["blocks"]
    verify(blocks)
    score(blocks)
