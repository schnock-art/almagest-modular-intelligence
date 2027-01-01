"""Resident trials and independent verification of finite traces."""
import random
import subprocess
import time
import psutil
from m314_store import ROOT
from m6 import rpc
from a45_tasks import request
from i5_plan import CHANNELS, POLICIES, episode, world, reference
from i5_probes import memory, relations, options

BIN = ROOT/"target/release/a45.exe"
CHECK = ROOT/"target/release/i5.exe"
ROUTES = "direct compiled memo hierarchy retrieve discover break adaptive".split()
clock = time.perf_counter_ns


def cells(profile):
    offset,n = dict(Smoke=(30100,2),Pilot=(30200,4),Standard=(30300,8),Comprehensive=(30400,32))[profile]
    for i in range(n):
        yield (offset+i,profile in ("Standard","Comprehensive"),8 if profile=="Comprehensive" else 2)


def samples(seed,held):
    for family,n,d in [("cheap",1,2),("cheap",6,4),("repeat",1000,6),
                       ("fork" if held else "braid",181,4)]:
        yield request((seed,family,n,d),"direct")


def choose(a,q):
    if a=="break":
        return "compiled" if q["n"]>=3 else "direct"
    if a=="adaptive":
        # Each service window may invest once in a shorter representation.
        size = len(q["path"])
        if q["n"]==1 or q["n"]>8:
            return "direct" if q["n"]==1 else "compiled"
        plain = built = 0
        for _ in range(q["n"]):
            built += 2
            plain = min(size+plain,size+4+built)
        return "compiled" if plain < size*q["n"] else "direct"
    return a


def route(proc,q,arm,bank):
    start = clock()
    a = choose(arm,q)
    selection = clock()-start
    extra = []
    if a=="discover":
        h = rpc(proc,dict(q,arm="hierarchy",n=1))
        rules = [[i] for i in range(4)]
        for i,j in h["rules"]:
            rules.append(rules[i]+rules[j])
        if sum([rules[i] for i in h["path"]],[])!=q["path"]:
            raise ValueError("binding")
        extra.append(h["wall"])
        a = "compiled"
    if a=="retrieve":
        key = (tuple(q["path"]),q["k"],q["unit"],1)
        # Finite procedure table validated against direct execution before admission.
        if key not in bank:
            row = rpc(proc,dict(q,x=0,n=181,arm="compiled"))
            direct = rpc(proc,dict(q,x=0,n=181))
            if direct["answers"]!=row["answers"] or not q["grant"]:
                raise ValueError("invalid table")
            bank[key] = bytes(row["answers"])
            extra.extend([row["wall"],direct["wall"]])
        if not q["grant"]:
            raise ValueError("revoked")
        lookup = bank[key]
        before = clock()
        answers = [lookup[((q["x"]+i*17)*32)%181] for i in range(q["n"])]
        result = dict(answers=answers,bytes=len(lookup),wall=clock()-before)
    else:
        result = rpc(proc,dict(q,arm=a))
    result.update(total=clock()-start,select=selection,extra=extra,chosen=a)
    return result


def measure(plan,folder):
    seed,held,n = plan
    rng = random.Random(seed)
    start = clock()
    data = dict(real=[],check=[],sim={},probes=[])
    with subprocess.Popen([BIN],stdin=-1,stdout=-1) as proc:
        worker = psutil.Process(proc.pid)
        rpc(proc,next(samples(seed,held)))
        data["setup"] = clock()-start
        banks = {a:{} for a in ROUTES}
        for rep in range(3):
            for q in samples(seed,held):
                q["x"] = (q["x"]+rep)%181
                for a in rng.sample(ROUTES,len(ROUTES)):
                    data["real"].append([a,route(proc,q,a,banks[a])])
        data["cpu"] = sum(worker.cpu_times()[:2])
        data["peak"] = getattr(worker.memory_info(),"peak_wset",None)
        proc.stdin.close()
        if proc.wait(timeout=10):
            raise ValueError("A45 worker")
    with subprocess.Popen([CHECK],stdin=-1,stdout=-1) as proc:
        q = list(samples(seed,held))[2]
        inputs = random.Random(seed).choices(range(181),k=1000)
        for a in rng.sample([True,False],2):
            data["check"].append([a,rpc(proc,dict(q,compiled=a,inputs=inputs))])
        proc.stdin.close()
        if proc.wait(timeout=10):
            raise ValueError("check worker")
    for i in range(n):
        s = seed*100+i
        for c in CHANNELS:
            args = world(s,held,c)
            data["sim"][str(i)+c] = {p:episode(p,*args) for p in POLICIES}
        t = clock()
        m = memory(s)
        u = clock()
        r = relations(s)
        data["probes"].append([m,r,u-t,clock()-u,options(s)])
    return data


def verify(trace,jobs,revisions):
    state = cost = 0
    if len(trace)>8:
        raise ValueError("extra action")
    for (action,paid,after),job,changed in zip(trace,jobs,revisions):
        if changed:
            state = -abs(state)
        if action=="direct":
            cost += 5
        elif action=="retrieve" and job==state:
            cost += 1
        elif action=="repair" and state<0:
            state *= -1
            cost += 4 if job==state else 8
        elif action in ("acquire1","acquire2") and int(action[-1])!=abs(state):
            cost += 5 if job==state else 9
            state = -int(action[-1])
        else:
            raise ValueError("ineligible")
        if (paid,after)!=(cost,state) or cost>28:
            raise ValueError("budget")
    return len(trace)==8


def expected(q,inputs):
    def apply(x):
        for op in q["path"]:
            if op==0:
                x = 180-x
            if op==1:
                x = (x+q["k"])%181
        return x
    table = list(map(apply,range(181)))
    return [table[x] for x in inputs]


def audit_cell(plan,data,folder):
    seed,held,n = plan
    rng = random.Random(seed)
    k = 0
    for rep in range(3):
        for q in samples(seed,held):
            answers = expected(q,[(q["x"]+rep+i*17)%181 for i in range(q["n"])])
            for arm in rng.sample(ROUTES,len(ROUTES)):
                a,r = data["real"][k]
                k += 1
                if arm!=a or answers!=r["answers"] or not 0<=r["wall"]<=r["total"] or r["total"]<=0:
                    raise ValueError("service or timing")
    if k!=len(data["real"]) or len(data["probes"])!=n:
        raise ValueError("population")
    q = list(samples(seed,held))[2]
    answers = expected(q,random.Random(seed).choices(range(181),k=1000))
    if [a for a,r in data["check"]]!=rng.sample([True,False],2):
        raise ValueError("control pair")
    for a,r in data["check"]:
        if answers!=r["answers"] or r["wall"]>r["rpc"] or r["ops"]!=(2 if a and q["path"].count(0)%2 else 1 if a else len(q["path"])):
            raise ValueError("independent compiler")
    for i in range(n):
        s = seed*100+i
        if data["probes"][i][:2]!=[memory(s),relations(s)] or data["probes"][i][4]!=options(s):
            raise ValueError("probe drift")
        for c in CHANNELS:
            jobs,revs,model = world(s,held,c)
            optimum = reference(jobs,revs)
            for p in POLICIES:
                trace = data["sim"][str(i)+c][p]["trace"]
                done = verify(trace,jobs,revs)
                if trace!=episode(p,jobs,revs,model)["trace"] or done and trace[-1][1]<optimum:
                    raise ValueError("replay")
                if c=="exact" and p=="eight" and (done!=(optimum<=28) or done and trace[-1][1]!=optimum):
                    raise ValueError("exact solver mismatch")
    data["verified"] = k//len(ROUTES)
    return [(plan,data)]
