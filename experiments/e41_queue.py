"""Serial service queues over the frozen E4 worker."""
import random
from statistics import median
from time import perf_counter_ns as clock

from e4_blind import diagnose
from e4_jobs import check, image, evidence, ideal
from m314_store import encode

RECIPES = [
    "fresh lookup", "fresh check convert", "fresh rebind plan", "fresh build execute validate",
    "reuse convert", "reuse plan validate", "hand fresh check", "hand lookup rebind",
    "capacity convert", "capacity build plan", "capacity execute validate fresh",
    "constraints lookup", "constraints integral rebind", "integral check convert",
    "integral plan candidates template", "integral_cached check", "capacity_cached plan rebind",
    "constraints_cached build convert", "encode candidates", "encode convert validate",
    "execute candidates template", "rebind convert lookup", "plan check build",
    "fresh integral template", "readout capacity", "readout encode lookup",
]
SWAP = ["hand","reuse","reuse","hand","hand","fresh","reuse","fresh",
        "capacity_cached","capacity_cached","capacity_cached","constraints_cached",
        "constraints_cached","integral_cached","integral_cached","integral","capacity",
        "constraints","cached","cached","join","join","join","reuse","fixed","fixed"]
RATES = dict(fresh=240,reuse=110,hand=40,capacity=2300,constraints=9000,integral=3300,
             lookup=20,validate=80,plan=110,convert=200,build=450,execute=55,
             check=30,rebind=900,template=500,candidates=150,encode=12500,readout=10000000)


def spec(f,i,seed=84100):
    rng=random.Random(seed+100*f+i)
    names=RECIPES[f].split() if f>=0 else ["fresh","capacity","execute"]
    width=rng.choice([8,64,256,1024,2048])
    level=rng.choice([22,40,60,98]) if not set(names)&{"fresh","reuse","hand","validate","convert"} else 98
    if level<98:
        width=0
    target=rng.uniform(.4,.85)*1e6 if "readout" not in names else 10e6
    hot=rng.randrange(len(names))
    calls={}
    for j,k in enumerate(names):
        unit=RATES[k.removesuffix("_cached")]
        unit+=width*dict(hand=.75,validate=.75,convert=.19,reuse=.07,fresh=.83).get(k,0)
        weight=1 if j!=hot or i<6 else (1.5 if i<10 else rng.uniform(3,6))
        calls[k]=max(1,int(target*weight/unit))
    alt=SWAP[f] if f>=0 else "reuse"
    if i==18:
        alt="neutral"
    if i==19:
        alt="dropped"
    return dict(level=level,width=width,calls=calls,alt=alt,split=2+i%4 if f in (20,21,22) else 1)


def execute(j,s,alt=False,omit=None,trace=False):
    times={}
    start=clock()
    for idx,(op,n) in enumerate(s["calls"].items()):
        if op==omit:
            continue
        if trace:
            t=clock()
        mode=s["alt"] if alt and idx==0 else "neutral"
        if mode=="dropped":
            return clock()-start,{},False
        if op=="readout":
            for seq in range(n):
                item=image(170,340,seq)
                r=evidence(j.engine,item,[0,0,800,400])
                result=j.rpc("fixed" if mode=="fixed" else "fresh",r)
                check(r,result)
                check(ideal(r,170,340),result)
        elif op=="encode":
            record=j.frozen["panel"][1]
            ref=encode(record)
            for _ in range(n):
                payload=ref if mode=="cached" else encode(record)
                if payload!=ref:
                    raise ValueError("representation")
        else:
            parts=s["split"] if idx==0 and mode!="join" else 1
            name=op if mode in ("join","neutral") else mode
            for m in range(parts):
                size=n//parts+int(m<n%parts)
                if size:
                    j.rpc("probe",[s["level"],s["width"],name,size])
        if trace:
            times[op]=clock()-t
    return clock()-start,times,True


def collect(j,f,i,seed=84100):
    s=spec(f,i,seed)
    rng=random.Random(seed+20000+f*100+i)
    names=list(s["calls"])
    rng.shuffle(names)
    keys={k:str(rng.getrandbits(64)) for k in names}
    histories=[execute(j,s,trace=True) for _ in range(3)]
    start=clock()
    d=diagnose([(t,{keys[k]:v[k] for k in names}) for t,v,_ in histories],
               {keys[k]:s["calls"][k] for k in names},{},list(keys.values()),0)
    elapsed=clock()-start
    decode={v:k for k,v in keys.items()}
    blocks=[]
    for _ in range(2):
        arms=["base","alt",*names]
        rng.shuffle(arms)
        b={}
        for key in arms:
            wall,_,ok=execute(j,s,key=="alt",key)
            if ok!=(key!="alt" or s["alt"]!="dropped"):
                raise ValueError("outcome")
            b[key]=wall
        blocks.append(b)
    return dict(spec=s,blocks=blocks,trace=histories,decision_ns=elapsed,
                call=decode.get(d["call"]),rank=[decode[k] for k in d["rank"]],
                support=d["support"],controls={k:decode[v] for k,v in d["controls"].items()},
                shares={decode[k]:v for k,v in d["share"].items()})
