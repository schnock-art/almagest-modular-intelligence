# SPDX-License-Identifier: MPL-2.0
"""Separate versioned panels. Only adapters call the frozen mechanisms."""
import json
import random
import subprocess
import time
from collections import Counter
from contextlib import contextmanager

import a3
import language
from b3_exam import ROOT, spatial
from b3_memory import oracle
from m5_design import request

SIZES = {"Smoke":300, "Standard":6000, "Comprehensive":30000}


@contextmanager
def worker(exe):
    with subprocess.Popen([exe], stdin=-1, stdout=-1) as proc:
        try:
            yield a3.rpc(proc)
        finally:
            proc.stdin.close()


def scenes(i):
    doc, goal, _, expected = spatial(i, 73101)
    color, side = goal["target"]["color"], goal["relation"]
    phrase = f"{color} objects {side} of the sphere"
    questions = [f"Count the {phrase}.", f"How many {phrase}?",
                 f"What is the number of {phrase}?", f"Are there any {phrase}?",
                 f"Are there no {phrase}?", f"How many objects {side} of the sphere are {color}?",
                 f"Which number describes the tally of {phrase}?",
                 f"Count the {color} things that are positioned to the {side} of the sphere."]
    k = i % len(questions)
    if k in (3,4):
        goal.update(op="exist" if k==3 else "none", result="truth")
        expected = "yes" if (int(expected)>0)==(k==3) else "no"
    a = language.solve(goal, language.evidence(doc))
    b = language.ask(questions[k], doc)
    return dict(family=f"scene-{k}", A=a.get("answer")==expected,
                B=b.get("answer")==expected and b.get("goal")==goal,
                issued=b["status"]=="executed", error=b.get("reason"))


def units(i, call):
    # Same source quantities in the A3 interval test and independent evaluator.
    from a3_tasks import clause
    x = (i*31)%251
    low, high = i%12, 13+i%12
    c = clause("closed",[low,x,high],"mm",[[0,1],[1,2]],"b310","gate","receiver")
    c["units"]=["cm","mm","cm"]
    c["frames"]=[17]*3
    problem=dict(observation="b31",clauses=[c],budget=32)
    _,results=call("evaluate",["compiler",[problem]])
    y=results[0].get("Ok",{}).get("answer")
    return dict(family="mixed-unit interval",A=y==str(low*10<=x<=high*10).lower(),issued=y is not None)


def benchmark(profile, department):
    from a3_tasks import targets
    with worker(a3.BIN) as call:
        for i in range(SIZES[profile]//3):
            if department in ("all","scene"):
                yield f"scene/{i}", lambda: scenes(i)
            if department in ("all","units"):
                yield f"units/{i}", lambda: units(i,call)
            if department in ("all","composition"):
                def composition():
                    panel=targets(73101+i)
                    r=panel[(i*7)%len(panel)]
                    _,out=call("evaluate",["compiler",[r["problem"]]])
                    refusal="Err" in out[0]
                    correct=refusal if r["expected"] is None else out[0].get("Ok",{}).get("answer")==r["expected"]
                    return dict(family="A3/"+r["kind"],A=correct,issued=not refusal,
                                expected_refusal=r["expected"] is None)
                yield f"composition/{i}",composition


def external():
    # Reconstruct only previously retired E4.2 CLEVR membership.
    import a2_freeze
    from e42_data import language as retired
    from b1 import execute
    import a3_external as ext
    with worker(a3.BIN) as call:
        call("source",ext.member_sources())
        for name,c in retired().items():
            if not name.startswith(("scene","follow")):
                continue
            def evaluate():
                scene=c["scene"]
                q=ext.interpret(c["q"],scene["objects"])
                y=ext.evaluate(call,[q])["answer"] if q else None
                h=execute(scene["objects"],scene["relationships"],c["ref"])
                return dict(family="CLEVR historical",H=h==c["gold"],issued=q is not None,
                            B={"true":"yes","false":"no"}.get(y)==c["gold"])
            yield name,evaluate


def lifetime(kind,n,block):
    rng=random.Random(73101+block)
    q=request(73101+block,"cheap" if kind=="cheap" else "stable","never")
    jobs=[]
    for j in range(n):
        k,v,width,_=q["jobs"][j%len(q["jobs"])]
        if kind in ("sparse","dense"):
            # M5 identifies 256 evidence versions. Revisit the same matrix on wrap.
            period = 100 if kind == "sparse" else 5
            v = (j // period) % 256
        jobs.append([k,v,width,rng.randrange(10000)])
    q["jobs"]=jobs
    expected=oracle(jobs)
    exe=ROOT/"target/release/m5.exe"
    arms={}
    def measure(call,policy):
        start=time.perf_counter()
        r=call("run",dict(q,policy=policy))
        elapsed=time.perf_counter()-start
        return dict(wall=elapsed,kernel=r["ns"]/1e9,stats=r["stats"],
                    verified=bool(abs(expected-r["sum"])<1e-6))
    for mode in rng.sample(["fresh","resident"],2):
        start=time.perf_counter()
        with worker(exe) as call:
            if mode=="fresh":
                arms["fresh"]=measure(call,"never")
            else:
                warm=dict(q,jobs=jobs[:1])
                call("run",warm)
                arms["setup"]=time.perf_counter()-start
                for p in (["never","lru"] if block%2 else ["lru","never"]):
                    arms[p]=measure(call,p)
        if mode=="fresh":
            arms["fresh"]["wall"]=time.perf_counter()-start
    return dict(family=kind,n=n,block=block,arms=arms)


def memory(profile):
    smoke=profile=="Smoke"
    for n in ([1,10,100] if smoke else [1,10,100,1000,10000]):
        for kind in ("stable","cheap","sparse","dense"):
            for b in range(2 if smoke else 8):
                yield f"{kind}/{n}/{b}",lambda: lifetime(kind,n,b)
