"""Post-hoc linked memory and revocation check on previously evaluated tasks."""
import json
from statistics import median
import subprocess
import sys
from time import perf_counter_ns as now

from a4_tasks import tasks,FAMILIES
from m314_store import BASE,ROOT,atomic,digest,encode,exclusive,save


def run(path):
    records=[]
    abstain=0
    with exclusive(BASE/"benchmark.lock"),subprocess.Popen([ROOT/"target/release/a4-ledger.exe"],
            stdin=-1,stdout=-1) as w:
        for i in range(24):
            for k in range(len(FAMILIES)):
                start=now()
                rows,queries,truth,_=tasks(106000+i,k)
                acquired=now()-start
                w.stdin.write(encode([rows,queries])+b"\n")
                w.stdin.flush()
                row=json.loads(w.stdout.readline())
                elapsed=now()-start
                if row is None:
                    abstain+=1
                    continue
                if row[0]!=truth:
                    raise ValueError("incorrect release")
                records.append([i,k,acquired,elapsed,row[1][1],*row[2:]])
    if len(records)!=174:
        raise ValueError("changed coverage")
    key=digest((path/"manifest.json").read_bytes())
    aggregate=dict(released=len(records),abstained=abstain,repair=sum(row[-1] for row in records),
                   medians=[median(x[i] for x in records) for i in range(2,9)],
                   digest=save(path/"ledger.local",key,records))
    atomic(path/"ledger.json",encode(aggregate))
    print(aggregate)


if __name__=="__main__":
    run(BASE/"a4"/str(int(sys.argv[1])))
