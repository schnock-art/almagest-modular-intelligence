"""Independent Python accounting and bounded store reference for the Rust actions."""
import json
from collections import OrderedDict
from statistics import median
import sys
from r1 import BASE,POLICIES,SCENARIOS,public
from m314_store import encode,atomic


def need(ok):
    if not ok:raise ValueError("audit mismatch")


def check(row,p):
    ledger=OrderedDict()
    decisions=row["policies"][p]
    total=decisions["ns"]
    for t,(s,(why,on,charge,evict,size)) in enumerate(zip(row["steps"],decisions["actions"],strict=True)):
        need(not on or s["valid"])
        need(size<=4096)
        key=(s["work"],s["host"],s["rev"])
        if p=="decision":key=1
        if p=="identity":key=s["work"]
        if p=="exact":key=(*key,s["demand"],s["setup"])
        if key in ledger and t-ledger[key][0]>={"bounded":8,"expiry":4}.get(p,100):
            del ledger[key]
        cached=ledger.get(key)
        trial=(not cached or (p in ["identity","decision"] and cached[2])) and p!="never"
        need(trial==bool(charge))
        need(evict==(trial and p!="recompute" and len(ledger)==4 and key not in ledger))
        if trial:
            x,y=map(median,zip(*s["repeats"]))
            need([x,y]==s["probe"] and sum(map(sum,s["repeats"]))==charge)
            accept=s["valid"] and (x-y)*s["demand"]>s["setup"]
            if p!="recompute":
                if evict:ledger.popitem(last=False)
                ledger[key]=(t,x-y,accept,s["valid"])
                ledger.move_to_end(key)
        elif cached:
            if p=="lru":ledger.move_to_end(key)
            if p in ("summary","full","bounded","lru","fifo","expiry"):
                accept=cached[3] and cached[1]*s["demand"]>s["setup"]
            else:accept=cached[2]
        else:accept=False
        need(on==(accept and s["valid"]))
        total+=charge+s["service"][int(on)]*s["demand"]+int(on)*s["setup"]
    return total


def audit(path):
    data=json.loads((path/"raw.json").read_bytes())
    report=json.loads((path/"review.json").read_bytes())
    rows=[r for g in data["groups"] for r in g["rows"]]
    need(len(rows)==320 and all(len(x["steps"])==24 for x in rows))
    need(all("service" not in s for r in rows for s in public(r["steps"])))
    for p in POLICIES:
        costs=[check(r,p) for r in rows]
        need(sum(costs)==round(report["policies"][p]["total"]*1e9))
    for row in rows:
        need(row["policies"]["full"]["actions"] and
             [a[:4] for a in row["policies"]["summary"]["actions"]]==
             [a[:4] for a in row["policies"]["full"]["actions"]])
    live=json.loads((path/"live.json").read_bytes())
    need(len(live)==72)
    keys={(r["block"],r["f"]) for r in live}
    common=[k for k in keys if all(r["energy"] for r in live if (r["block"],r["f"])==k)]
    out={}
    for p in ("never","recompute","summary"):
        cells=[r for r in live if r["policy"]==p]
        need(len(cells)==len(keys)==24)
        out[p]=dict(wall_s=sum(x["ns"] for x in cells)/1e9,cpu_s=sum(x["cpu_s"] for x in cells),
                    matched=len(common),joules=sum(x["energy"] for x in cells if (x["block"],x["f"]) in common),
                    active=sum(x["on"] for x in cells))
    print("audited",len(rows)*24*len(POLICIES),out)
    atomic(path/"live-summary.json",encode(out))


if __name__=="__main__":
    audit(BASE/"r1"/str(int(sys.argv[1])))
