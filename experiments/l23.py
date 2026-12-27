"""Separate release controllers. Local files only."""
import argparse
import json
import random
import subprocess
from time import perf_counter_ns as now
from m314_store import BASE,ROOT,read,save,signature,digest,encode,exclusive
from e42_local import Meter
from l22_trial import sample
from l22_parse import translate
from l22_graph import plan
from l3_ground import Engine,cv,np,image_answer
from l3_trial import instance,window,ambiguity
from l3_data import draw,panel,instruments,ASK


def identity(stage):
    names=["experiments/l23.py","docs/l23-protocol.md","experiments/b1.py","experiments/l_graph.py"]
    if stage=="l3":
        names+=["experiments/l3_"+n+".py" for n in ("ground","trial","data")]+["perception/engine.py","perception/sources.py"]
    else:
        names+=["experiments/l22_"+n+".py" for n in ("graph","parse","trial")]+["experiments/l21_model.py","experiments/l21_semantics.py"]
    return digest(encode(signature(names)))


def demo():
    obs=json.loads((ROOT/"fixtures/language.json").read_bytes())["objects"]
    folder=ROOT/"target/l3-demo"
    folder.mkdir(exist_ok=True)
    for name,rgb in [("panel",panel(16.2,35.6)),("scene",draw([dict(o,x=130*o["x"],y=140) for o in obs]))]:
        if not cv.imwrite(str(folder/(name+".png")),cv.cvtColor(rgb,cv.COLOR_RGB2BGR)):
            raise ValueError("image write")
    print(folder)


def study(stage,path,key):
    def once(name,fn):
        f=path/name
        if not f.exists():
            save(f,key,fn())
        return read(f,key)
    if stage=="l22":
        rows=once("cases",sample)
        if not (path/"pred").exists():
            subprocess.run([ROOT/"target/l2-env/Scripts/python.exe",ROOT/"experiments/l22_trial.py",path.name,key],
                           input=encode([c["q"] for c in rows]),check=True)
        read(path/"pred",key,verify_only=True)
    else:
        with Engine() as engine:
            once("cold",lambda:engine.cold_ns)
            for visual in (False,True):
                for j in range(8):
                    once(f"{int(visual)}-{j}",lambda:[instance(engine,i,visual) for i in range(j*12,j*12+12)])
            once("ambiguity",lambda:[ambiguity(i) for i in range(256)])
            inputs=[]
            for i in range(48):
                rgb=instruments(i)[0]
                for j in (0,1,2,5):
                    inputs.append((i,rgb,ASK[j][0]))
            inputs*=2
            random.Random(503).shuffle(inputs)
            meter=Meter()
            try:
                for route in ("full","select","cache"):
                    meta,values=once(route,lambda:meter.observe(None,lambda:window(engine,inputs,route)))
                    if len(values)!=len(inputs):raise ValueError("timing")
            finally:meter.close()
    print(stage,"complete",key)


def main(stage,args):
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices=["demo","pilot","run","review","trace","graph"])
    cli.add_argument("run",type=int,nargs="?",default=1)
    cli.add_argument("--case",type=int,default=0)
    cli.add_argument("--question",default="Are there more cubes than spheres?")
    a=cli.parse_args(args)
    if a.run<1:cli.error("positive run")
    if a.action=="demo":return demo()
    if a.action=="graph":
        print(json.dumps(dict(text=a.question,span=[0,len(a.question)],**plan(translate(a.question)[0])),indent=2))
        return
    if a.action=="pilot":
        if stage=="l22":
            for q in ["Are there more cubes than spheres?","What shape is the thing that has the same color as the red ball?","Count red things except cubes"]:
                print(plan(translate(q)[0]))
        else:
            with Engine() as e:
                print(image_answer(ASK[2][0],panel(16.2,35.6),e)["result"])
        return
    path=BASE/stage/str(a.run)
    with exclusive(BASE/"l23.lock"):
        key=identity(stage)
        if a.action=="run":study(stage,path,key)
        else:
            from l23_review import review
            review(stage,path,key,a.case if a.action=="trace" else None)
