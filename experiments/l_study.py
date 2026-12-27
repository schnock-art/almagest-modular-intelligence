"""Separate L1 ceiling and L2 translation stages."""
import json
import sys
from time import perf_counter_ns as now
from m314_store import BASE,ROOT,read,save,exclusive,digest,encode,signature,atomic
from language import ask,solve,parse,goal,evidence
from l_data import external,transfer

DIR=BASE/"language"
L1=["experiments/"+p+".py" for p in ("language","l_data","b1","b1_registry")]+["fixtures/language.json","docs/l1-protocol.md"]


def pilot():
    doc=json.loads((ROOT/"fixtures/language.json").read_bytes())
    for q in ("Count red objects left of the sphere","What color is the ball?","Count red objects left of the cube","Convert 2 m to cm"):
        print(ask(q,doc))


def panels(path):
    return read(path/"panels",digest(encode(signature(L1))))


def evaluate(path):
    import numpy as np
    key=digest(encode(signature(L1)))
    if not (path/"panels").exists():
        start=now()
        broad,simple,n=external()
        scan=transfer()
        save(path/"panels",key,[broad,simple,n,scan,now()-start])
    broad,simple,n,scan,elapsed=panels(path)
    from collections import defaultdict
    clusters=defaultdict(list)
    summary=dict(retired=n,scan=scan,prep_s=elapsed/1e9)
    for name,rows in [("broad",broad),("simple",simple)]:
        correct=parsed=0
        sizes=[]
        for row in rows:
            g=row["goal"]
            if g:
                v=solve(g,row["scene"])
                if v["answer"]!=row["gold"]:
                    raise ValueError("compilation mismatch")
                sizes.append([len(encode(g)),len(encode(v["steps"]))])
                correct+=1
            if name=="broad":
                clusters[row["family"]].append(int(bool(g)))
            try:
                parsed+=parse(row["q"])==g
            except ValueError:
                pass
        summary[name]=dict(n=len(rows),ceiling=correct,grammar_exact=parsed,
                           mean_bytes=np.mean(sizes,axis=0).tolist() if sizes else [])
    z=np.array([[sum(v),len(v)] for v in clusters.values()])
    samples=z[np.random.default_rng(321).integers(len(z),size=(20000,len(z)))].sum(1)
    summary.update(families=len(z),interval=np.quantile(samples[:,0]/samples[:,1],[.025,.975]).tolist())
    atomic(path/"l1.json",encode(summary))
    print(summary)


def main(stage,args):
    if not args:
        raise SystemExit("l1 pilot|run|review or l2 pilot|train|evaluate|compare|trace [run]")
    action=args[0]
    n=int(args[1]) if len(args)>1 else 1
    if n<1:
        raise ValueError("positive run number")
    path=DIR/str(n)
    with exclusive(DIR/"lock"):
        if stage=="l2":
            from l_controller import run
            run(action,path,args[2:])
        elif action=="pilot":
            pilot()
        elif action=="run":
            evaluate(path)
        elif action=="review":
            print((path/"l1.json").read_text())
        else:
            raise ValueError("unknown action")
