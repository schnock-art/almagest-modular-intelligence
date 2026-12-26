"""A2 local replay and frozen evidence construction. Never starts a sensor."""
import copy
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from m314_store import BASE, ROOT, atomic, encode

sys.path.insert(0,str(ROOT/"perception"))
from engine import Engine, representation, QUESTION
from sources import frame, panel, read_image, Frame, replay
import numpy as np

AMI = ROOT/"target/release/ami.exe"
TASKS = ["selected","warmer","joint"]
PAIRS = [(100,250),(100,251),(150,250),(151,250),(149,250),(0,310),
         (-20,280),(170,340),(210,320),(200,300),(250,330),(190,180)]


def evidence(engine, item, rect):
    x,y,w,h = rect
    m = item.meta
    context = {k:m[k] for k in ("stream","device","revision","frame","size","clock")}
    expected = dict(context=context, crop=rect, **{k:m[k] for k in ("id","sequence","timestamp_ns")})
    region = dict(id=f"{m['id']}/crop/{x}/{y}/{w}/{h}", parent=m["id"], frame=m["frame"],
                  revision=m["revision"], rect=rect, to_parent=[[1,0,x],[0,1,y]])
    if x<0 or y<0 or w<2 or h<2 or x+w>m["size"][0] or y+h>m["size"][1]:
        raise ValueError("crop")
    child = Frame(item.rgb[y:y+h,x:x+w],dict(m,id=region["id"],size=[w,h]))
    tokens,_ = engine.extract(child,timed=False)
    return dict(schema="ami.a2.v1",endpoint="m4.rows.v1",expected=expected,observation=m,
                region=region,representation=representation(),tokens=tokens)


def render(engine, i, a, b):
    x = (0,16,17)[i%3]
    rgb = np.full((400,840,3),255,np.uint8)
    rgb[:,x:x+800] = panel(a/10,b/10)
    item = frame(rgb,"a2",i,i*100000000,"fixture.ns")
    key = hashlib.sha256(rgb.tobytes()).hexdigest()[:32]
    item.meta["id"] = f"a2/1/{i}/{key}"
    return evidence(engine,item,[x,0,800,400])


def ideal(record, a, b):
    r = copy.deepcopy(record)
    for t,label,n in zip(r["tokens"],"AB",(a,b)):
        t.update(text=f"{label} {n/10:.1f} C",confidence=100)
    return r


def compare(path):
    return {q:json.loads(subprocess.check_output([AMI,"a2","compare",q,path])) for q in TASKS}


def physical(engine,path):
    # Replay individual historical development records with disjoint sessions.
    from regions import ground
    result = []
    for line in path.read_text().splitlines():
        row = json.loads(line)
        key = row["sha256"]
        if len(key)!=64 or any(x not in "0123456789abcdef" for x in key):
            raise ValueError("digest")
        image = path.parent/(key+".png")
        if hashlib.sha256(image.read_bytes()).hexdigest()!=key:
            raise ValueError("image mismatch")
        rgb = read_image(image)
        if [rgb.shape[1],rgb.shape[0]]!=row["observation"]["size"]:
            raise ValueError("size")
        item = Frame(rgb,row["observation"])
        result.append(evidence(engine,item,[0,0,*item.meta["size"]]))
        match = ground(engine,item,QUESTION)
        print("M4 only",match["refusal"],[t["text"] for t in match.get("tokens",[])])
    for i,r in enumerate(result):
        p=BASE/"a2"/f"physical-{i}.json"
        atomic(p,encode([r]))
        print("A2",[x[0]["result"].get("Err",{}).get("reason","decision") for x in compare(p).values()])


def main():
    mode = sys.argv[1]
    with Engine() as engine:
        if mode=="demo":
            atomic(ROOT/"fixtures/a2/panel.json",encode(render(engine,100,162,356)))
        elif mode=="physical":
            physical(engine,Path(sys.argv[2]))
        elif mode=="replay":
            records=[]
            for item in replay(Path(sys.argv[2])):
                records.append(evidence(engine,item,[0,0,*item.meta["size"]]))
                if len(records)>256:
                    raise ValueError("limit 256")
            atomic(Path(sys.argv[3]),encode(records))
        elif mode=="freeze":
            directory=BASE/"a2"/sys.argv[2]
            render(engine,100,162,356)
            start=time.perf_counter_ns()
            records=[render(engine,i,a,b) for i,(a,b) in enumerate(PAIRS)]
            elapsed=time.perf_counter_ns()-start
            p=directory/"actual.json"
            atomic(p,encode(records))
            atomic(directory/"ideal.json",encode([ideal(r,*pair) for r,pair in zip(records,PAIRS)]))
            print("render+extract ms",elapsed/1e6,"digest",hashlib.sha256(p.read_bytes()).hexdigest())
            print([[t["text"],t["confidence"]] for r in records for t in r["tokens"]])
        else:
            raise ValueError(mode)


if __name__=="__main__":
    main()
