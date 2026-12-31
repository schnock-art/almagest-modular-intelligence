# SPDX-License-Identifier: MPL-2.0
"""Paired M5 operational lifetimes. No research response cache on either arm."""
from pathlib import Path
import json
import random
import subprocess
import time
import numpy as np
from m5_design import request
from b3_exam import ROOT,save

def oracle(jobs):
    matrices={}
    total=0.
    for key,v,n,q in jobs:
        if (key,v,n) not in matrices:
            a=np.fromfunction(lambda u,w:((u+w+key*3+u*w+v)%17)/20,(n,n))
            np.fill_diagonal(a,n+2+v)
            matrices[key,v,n]=np.linalg.inv(a)
        total+=(matrices[key,v,n]@((np.arange(n)*7+q*13)%37-18))[0]
    return total

def run(folder,blocks=4):
    cells=[]
    for i in range(blocks):
        for kind in ("stable","cheap","drift"):
            seed=552310+i
            proto=request(seed,kind,"never",small=kind=="drift")
            expected=oracle(proto["jobs"])
            for policy in random.Random(seed).sample(["never","lru"],2):
                q=dict(proto,policy=policy)
                start=time.perf_counter()
                raw=subprocess.run([str(ROOT/"target/release/m5.exe")],input=json.dumps(["run",q])+"\n",
                                   capture_output=True,text=True,timeout=30,check=True)
                seconds=time.perf_counter()-start
                r=json.loads(raw.stdout)
                cells.append(dict(block=i,kind=kind,policy=policy,jobs=len(q["jobs"]),verified=bool(abs(r["sum"]-expected)<1e-7),
                                  wall_s=seconds,kernel_s=r["ns"]/1e9,stats=r["stats"]))
    eligible=[c for c in cells if c["kind"]=="stable"]
    saving=None
    if all(c["verified"] for c in eligible):
        totals={p:sum(c["wall_s"] for c in eligible if c["policy"]==p) for p in ("never","lru")}
        saving=1-totals["lru"]/totals["never"]
    result=dict(panel="M5 synthetic lifetimes / 1",cells=cells,F12=saving,paired_blocks=blocks,
                scope="separate process per arm including startup; independent numerical checksum for each lifetime")
    save(folder/"memory-results.json",result)
    return result

