# SPDX-License-Identifier: MPL-2.0
"""Fixed synthetic pixel and memory controls, separate from primary panels."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from b3_exam import ROOT,BASE,save
from b3_memory import run
from a2_freeze import Engine,evidence
from e42_data import picture
from e42_review import target
from e4_jobs import WORKER
from a3 import rpc
from copy import deepcopy

def perception():
    cells=[]
    with Engine() as engine, subprocess.Popen([WORKER],stdin=-1,stdout=-1) as w:
        call=rpc(w)
        for i in [0,1,2,3,4,5,24,25,26,27,28,29]:
            item,c=picture(i)
            start=perf_counter()
            obs=evidence(engine,item,[0,0,800,400])
            seconds=perf_counter()-start
            supplied=deepcopy(obs)
            for j,t in enumerate(supplied["tokens"]):
                if j<2: t.update(text=" ".join(c["words"][j*3:j*3+3]),confidence=100)
            row=dict(scene=i,target=target(c),acquisition_s=seconds)
            for route,x in ([("A",supplied),("C",obs)] if i%2 else [("C",obs),("A",supplied)]):
                start=perf_counter()
                out=call("fresh",x)
                y=out.get("Ok",{}).get("answer","refuse")
                row[route]=dict(answer=y,ok=y==row["target"],seconds=perf_counter()-start)
            cells.append(row)
    return dict(cells=cells,F08=[sum(c["A"]["ok"]-c["C"]["ok"] for c in cells),len(cells)],
                scope="supplied text and confidence with identical segmentation and geometry; synthetic pixels")
def main(folder):
    config=json.loads((folder/"benchmark-results.json").read_bytes())["config"]
    manifest=json.loads((ROOT/"docs/b3-baseline.json").read_bytes())
    for name in ["e4","m5"]:
        actual=hashlib.sha256((ROOT/f"target/release/{name}.exe").read_bytes()).hexdigest()
        if config["snapshot"]==BASE and actual!=manifest["workers"][name]: raise ValueError("worker digest")
    if not (folder/"memory-results.json").exists(): run(folder)
    if not (folder/"perception-results.json").exists(): save(folder/"perception-results.json",perception())
if __name__=="__main__": main(Path(sys.argv[1]))
