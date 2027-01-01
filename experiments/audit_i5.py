"""Independent offline Round 030 reduction from validated I5/1 paired cells."""
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from m314_store import read, digest


def audit(folder):
    manifest = (folder/"manifest.json").read_bytes()
    key = digest(manifest)
    profile = json.loads(manifest)["profile"]
    blocks = {"Comprehensive":32,"Standard":8,"Pilot":4,"Smoke":2}[profile]
    reps = 8 if profile=="Comprehensive" else 2
    rates = defaultdict(list)
    wall = Counter()
    invalid_counts = set()
    for i in range(blocks):
        cell = read(folder/f"{i:05}.cell",f"{key}/{i}")
        if len(cell["probes"])!=reps or len(cell["real"])!=96:
            raise ValueError("population drift")
        for start in range(0,96,8):
            batch = dict(cell["real"][start:start+8])
            if len(batch)!=8 or len({tuple(r["answers"]) for r in batch.values()})!=1:
                raise ValueError("resident disagreement")
            for arm,r in batch.items():
                wall[arm] += r["total"]
        for j,(memory,relations,*_) in enumerate(cell["probes"]):
            for channel,policy in [("exact","eight"),("exact","greedy"),("exact","net"),
                                   ("exact","four"),("wrong","eight")]:
                t = cell["sim"][str(j)+channel][policy]["trace"]
                rates[channel+policy].append(len(t)==8 and t[-1][1]<=28)
            for arm in ("good/anticipate","good/present","bad/anticipate"):
                rates[arm].append(memory["rows"][arm][2])
            for pupil in memory["development"]:
                rates["delta"].append(pupil["matched"]-pupil["exchanged"])
                rates["reset"].append(pupil["equal_gap"])
            bad = 0
            for domain,fault,spread,valid,asked,needed,votes in relations:
                if fault=="distractor" and not spread:
                    if not valid:
                        raise ValueError("unexpected distractor")
                    rates["extra"].append(votes["purpose"] is True)
                if not valid:
                    bad += 1
                    rates["false"].append(votes["purpose"] is True)
            invalid_counts.add(bad)
    n = blocks*reps
    if len(invalid_counts)!=1 or len(rates["extra"])!=3*n or len(rates["delta"])!=4*n:
        raise ValueError("unequal denominators")
    a = {k:mean(v) for k,v in rates.items()}
    eight = a["exacteight"]
    good = a["good/anticipate"]
    values = [eight,eight-a["exactgreedy"],eight-a["exactnet"],eight-a["exactfour"],
              eight-a["wrongeight"],good-a["good/present"],good-a["bad/anticipate"],
              a["extra"],a["false"],1-wall["adaptive"]/wall["compiled"],a["delta"],
              a["reset"]/abs(a["delta"]) if abs(a["delta"])>=.05 else None]
    for filename in ("summary.json","analysis.json"):
        data = json.loads((folder/filename).read_bytes())
        if data["identity"]!=key:
            raise ValueError("wrong campaign")
        for i,value in enumerate(values,1):
            observed = data["forecast"][f"F{i:02}"]
            if value is None and observed is None:
                continue
            if value is None or observed is None or not math.isclose(100*value,observed,abs_tol=1e-10):
                raise ValueError(f"{filename} F{i:02} drift")
    print(profile,"12 fields agree",n,"episodes per policy",len(rates["false"]),"invalid cases")


if __name__=="__main__":
    audit(Path(sys.argv[1]))
