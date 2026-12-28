"""Evaluator-owned drawings and independent exact reference decisions."""
from sources import panel,cv
import numpy as np
import random

ASK=[
 ("Read instrument A",["read","a"]),("What is the temperature of B?",["read","b"]),
 ("What is the temperature difference between the two instruments?",["delta"]),
 ("Is B warmer than A?",["warmer"]),("Which instrument is hotter?",["max"]),
 ("Is A above 15 C?",["threshold","a","15"]),("Check the joint conditions",["joint"]),
 ("How warm is instrument B?",["read","b"])]
COLORS={"red":(205,20,25),"green":(20,160,25),"blue":(15,40,205)}


def draw(objects):
    rgb=np.full((360,640,3),255,np.uint8)
    for o in objects:
        x,y=o["x"],o["y"]
        color=COLORS[o["color"]]
        if o["shape"]=="sphere":
            cv.circle(rgb,(x,y),22,color,-1)
        else:
            cv.rectangle(rgb,(x-22,y-22),(x+22,y+22),color,-1)
    return rgb


def readings(i):
    rng=random.Random(15222+i)
    a=rng.randrange(42,244)
    b=rng.randrange(79,427)
    if i%8==1:b=a
    if i%8==3:b=a+100
    if i%8==5:a=-a
    if i%8==7:a=150
    return a,b


def labels(a,b):
    def truth(v):
        return True if all(v) else False if not any(v) else None
    d=b-a
    joint=truth([x>0 and y>500 and y-x>=200 for x in [2*a-1,2*a+1] for y in [2*b-1,2*b+1]])
    return [100*a,100*b,100*abs(d),truth([2*d-2>0,2*d+2>0]),
            "A" if d< -1 else "B" if d>1 else None,truth([2*a-1>300,2*a+1>300]),joint,100*b]


def instruments(i):
    a,b=readings(i)
    rgb=panel(a/10,b/10,["base","duplex","base","blur"][i//8%4])
    return rgb,[dict(text=f"{k} {v/10:.1f} C",row=k,confidence=100) for k,v in zip("AB",(a,b))],labels(a,b)


def objects(i):
    rng=random.Random(8537+i)
    coords=rng.sample([(x,y) for x in range(70,600,98) for y in range(60,340,85)],8)
    return [dict(x=x,y=y,color=rng.choice(list(COLORS)),shape="sphere" if j==0 else "cube")
            for j,(x,y) in enumerate(coords)]


def geometry(i):
    obs=objects(i)
    rgb=draw(obs)
    variant=i%4
    if variant==1:
        rgb=cv.flip(rgb,1)
        for o in obs:o["x"]=639-o["x"]
    if variant==2:
        rgb=cv.rotate(rgb,cv.ROTATE_90_CLOCKWISE)
        for o in obs:o["x"],o["y"]=359-o["y"],o["x"]
    if variant==3:
        rgb=cv.resize(rgb,(320,180),interpolation=cv.INTER_NEAREST)
        for o in obs:o["x"],o["y"]=o["x"]//2,o["y"]//2
    return rgb,obs


def geo_queries(obs):
    ref=obs[0]
    for j,r in enumerate(("left of","right of","above","below")):
        color=("red","blue","green","red")[j]
        ids=[o for o in obs if o["color"]==color and
             (o["x"]<ref["x"],o["x"]>ref["x"],o["y"]<ref["y"],o["y"]>ref["y"])[j]]
        yield f"How many {color} objects are {r} the sphere?",["objects","how many",color,r.split()[0],"sphere"],len(ids)
