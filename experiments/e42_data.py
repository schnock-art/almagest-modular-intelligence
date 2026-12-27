"""Frozen sampling frame. Only input() constructs model-visible data."""
import base64
import re
import b1
import e42_bridge as bridge
from e42_pilot import OCR,JOINT
from e42_local import digest,encode,payload
from sources import panel,cv,frame
import numpy as np


def order(k):
    return digest(encode(["e42",k]))


def language():
    b1.prepare("clevr")
    g=b1.groups("clevr","val")
    excluded=set()
    for tier in ("regression","milestone"):
        excluded.update(b1.choose("clevr",tier,b1.registry("clevr"),g,set())[0])
    for key,n in [(98410,192),("a4",256),("a41",320)]:
        excluded.update(sorted(g.keys()-excluded,key=lambda k:digest(encode(["clevr",key,k] if key==98410 else [key,k])))[:n])
    if len(excluded)!=1056:
        raise ValueError("prior panel drift")
    keys=sorted(g.keys()-excluded,key=order)
    cases={}
    for i,k in enumerate(keys[:64]):
        pairs=sorted(g[k],key=lambda t:order(t[1]["question_index"]))
        for j,(s,q) in enumerate(pairs[:2 if i<8 else 1]):
            cases[("follow" if j else "scene")+str(i)]=dict(scene=s,q=q["question"],gold=q["answer"],
                family=q["question_family_index"],ref=b1.plan(q["program"]),group=k)
    for i,k in enumerate(keys[64:80]):
        s=g[k][0][0]
        n=sum(o["shape"]=="cube" for o in s["objects"])
        q,y=[("How many cubes are there?",str(n)),("Count the blocks.",str(n)),
             ("Are there no cubes?","no" if n else "yes"),("What color is the object?","refuse"),
             ("How heavy is the largest item?","refuse"),("Are there any cubes?","yes" if n else "no")][i%6]
        cases["control"+str(i)]=dict(scene=s,q=q,gold=y,group=k)
    del g
    b1.prepare("gsm8k")
    meta=b1.registry("gsm8k")
    g=b1.groups("gsm8k",meta["evaluation"])
    train=set(b1.groups("gsm8k",meta["development"]))
    prior=b1.choose("gsm8k","milestone",meta,g,train)[0]
    for i,k in enumerate(sorted(g.keys()-train-set(prior),key=order)[:16]):
        q,y=g[k][0]
        cases["word"+str(i)]=dict(q=q,gold=str(bridge.Fraction(y.split("#### ")[-1].replace(",","").strip())),group=k)
    return cases


def picture(i):
    variant="base" if i<24 else ["duplex","blur","tilt","noise","lighting","shift","precision","unit","conflict","occlusion","glare","perspective"][i%12]
    a=81+(37*i)%144
    if i>=36:
        i+=3
    b=[a+180,218+i%23,258+i%9,a+100,288+i%31,351+i][i%6]
    if i%6==2:
        a=b-65
    if i%6==4:
        a=-a
    x,y=f"{a/10:.1f}",f"{b/10:.1f}"
    rgb=panel(a/10,b/10,"base" if variant=="perspective" else variant)
    if variant=="precision":
        rgb[:]=255
        x+="5"
        y+="8"
        for j,t in enumerate(["A  "+x+" C","B  "+y+" C"]):
            cv.putText(rgb,t,(80,140+j*200),cv.FONT_HERSHEY_SIMPLEX,3,(0,0,0),6,cv.LINE_AA)
    if variant=="tilt":
        rgb=cv.warpAffine(rgb,cv.getRotationMatrix2D((400,200),6,1),(800,400),borderValue=(255,)*3)
    if variant=="perspective":
        rgb=cv.warpPerspective(rgb,np.array([[1,.1,0],[.06,1,0],[.0002,.0001,1.]]),(800,400),borderValue=(255,)*3)
    if variant=="noise":
        rgb=np.clip(rgb.astype(float)+np.random.default_rng(i).normal(0,45,rgb.shape[:2])[:,:,None],0,255).astype(np.uint8)
    if variant=="lighting":
        rgb=(rgb.astype(float)*np.linspace(.18,.95,800)[None,:,None]).astype(np.uint8)
    if variant=="shift":
        rgb=np.roll(rgb,106,axis=1)
    item=frame(rgb,"a2",i,i*100000000,"fixture.ns")
    item.meta["id"]=f"a2/1/{i}/"+digest(rgb.tobytes())[:32]
    expected=["B" if variant=="conflict" else "A",x,"C","B",y,"V" if variant=="unit" else "C"]
    return item,dict(variant=variant,words=expected,invalid=variant in ("conflict","unit","occlusion"),
                     image=base64.b64encode(cv.imencode(".png",rgb)[1]).decode(),group=i)


def describe(scene,compact=False):
    lines=["Each row: ID size color material shape. L,F list IDs left of and in front of this object." if not compact else "Object attributes only:"]
    for i,o in enumerate(scene["objects"]):
        line=" ".join(o[k] for k in ("size","color","material","shape"))
        if not compact:
            line=f"{i} {line} L{scene['relationships']['left'][i]} F{scene['relationships']['front'][i]}"
        lines.append(line)
    return "\n".join(lines)


def body(model,mode,c,arm):
    if arm in ("ocr","joint"):
        return payload(model,mode,OCR if arm=="ocr" else JOINT,48,c["image"],threads=12)
    prompt=dict(typed=bridge.TYPED,program=bridge.PROGRAM,direct=bridge.ANSWER,
                number=bridge.DIRECT_MATH,math=bridge.MATH).get(arm,bridge.TYPED)
    schema=dict(typed=bridge.schema(["op","a","b"],bridge.OPS),program=bridge.schema(["p"]),
                math=bridge.schema(["expr"]))
    if arm in ("direct","full","compact"):
        prompt+="\n"+describe(c["scene"],arm=="compact")
    prompt+="\nQuestion: "+c["q"]
    return payload(model,mode,prompt,64,fmt=schema.get("typed" if arm in ("compact","full") else arm),threads=12)
