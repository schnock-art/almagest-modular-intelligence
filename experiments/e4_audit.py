"""Recheck frozen selections and export reviewable aggregate evidence."""
import csv
import io
import json
from statistics import median
import subprocess
import sys

from e4 import BASE, NAMES, atomic, counts, digest, encode, freeze, read
from e4_review import reduce


def audit(data):
    blocks=data["blocks"]
    replay=freeze(blocks[:3])
    results=reduce(data)
    totals=[0]*7
    for name,d in data["decisions"].items():
        for k,v in replay[name].items():
            if k not in ("diagnosis_ns","investment_ns") and v!=d[k]:
                raise ValueError("selection changed")
        paid=sum(c["ns"] for b in blocks[:3] for c in b[name].values())+d["diagnosis_ns"]
        if d["investment_ns"]!=paid:
            raise ValueError("accounting mismatch")
        for i,b in enumerate(blocks[3:]):
            r=b[name]
            delta=r["base"]["ns"]-r[d["invest"] or "base"]["ns"]
            totals[i]+=100*delta-paid
            if r["corrupt"]["ok"] or set(r["trace"]["stages"])!=counts(name,True).keys():
                raise ValueError("coverage")
            t=r["trace"]
            if sum(t["stages"].values())>t["ns"]:
                raise ValueError("overlap")
            if t["nested"]:
                n=t["nested"]
                if not (n["ocr_ns"]+n["copy_ns"]+n["preprocess_ns"]<=n["extraction_ns"]
                        <=t["stages"]["extract"] and n["copy_bytes"]==320000):
                    raise ValueError("nested times")
    print("100 jobs per case, net ms by block",[round(x/1e6,1) for x in totals])
    return results


def table(result):
    stream=io.StringIO(newline="")
    w=csv.writer(stream,lineterminator="\n")
    w.writerow("case call reference choice retain baseline_ns investment_ns diagnosis_ns "
               "monitor_fraction arm predicted median low high wins predicted_break observed_break "
               "net100_ns batch_ns cpu_ms package_j".split())
    for name,r in result["cases"].items():
        d=r["diagnosis"]
        for k in ["base",*sorted(r["options"]),*(["kernel"] if name in ("tiny","dense") else [])]:
            a=r["options"].get(k,{})
            p=r["physical"].get(k,{})
            w.writerow([name,d["call"],r["reference"],d["invest"],r["decision"],
                        r["baseline_ns"],d["investment_ns"],d["diagnosis_ns"],r["monitor"]["median"],
                        k,a.get("predicted"),*[a.get("actual",{}).get(z) for z in ("median","low","high","wins")],
                        a.get("predicted_payback"),a.get("payback"),a.get("net_ns",{}).get("100"),
                        p.get("ns"),p.get("cpu_ms"),p.get("joules")])
    return stream.getvalue().encode()


def main():
    path=BASE/"e4"/str(int(sys.argv[1]))
    raw=json.loads((path/"raw.json").read_bytes())
    atomic(path/"measurements.csv",table(audit(raw)))
    if sys.argv[2:]==["--historical"]:
        # Run 1 stopped after all timing checkpoints and before the first meter checkpoint.
        old=BASE/"e4"/"1"
        meta=raw["meta"]
        meta["source"]["experiments/e4.py"]=digest(subprocess.check_output(
            ["git","show","2efca68:experiments/e4.py"]))
        key=digest(encode(meta))
        previous=audit(dict(blocks=[read(old/f"{i}.bin",key+str(i)) for i in range(10)],
                            windows=[],**read(old/"decision.bin",key)))
        atomic(old/"measurements.csv",table(previous))


if __name__=="__main__":
    main()
