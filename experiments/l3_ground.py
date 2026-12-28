"""Bounded image grounding. M4 for two-row displays, OpenCV for isolated glyphs."""
import argparse
import json
import re
from time import perf_counter_ns as now,process_time_ns
from decimal import Decimal
from a2_freeze import Engine,frame,np
from sources import cv,read_image
from a2_audit import envelope
from language import require
from m314_store import digest,encode

PATTERNS=[
 ("delta",r"(?:what is |calculate )?(?:the )?(?:temperature )?difference between (?:the two instruments|a and b)"),
 ("warmer",r"(?:is b warmer than a|does b exceed a)"),
 ("max",r"(?:which instrument is (?:hotter|warmer)|which reading is higher)"),
 ("joint",r"(?:does the panel satisfy the joint temperature test|check the joint conditions)"),
 ("read",r"(?:read|what is the temperature of|give the reading of) (?:instrument )?([ab])"),
 ("threshold",r"is (?:instrument )?([ab]) above (-?[0-9]{1,2}) (?:c|degrees celsius)"),
 ("objects",r"(how many|are there any) (red|blue|green) objects (?:are )?(left|right|above|below)(?: of)? the (sphere|cube)")]


def parse(q):
    require(isinstance(q,str) and 0<len(q)<=200,"question")
    for op,pattern in PATTERNS:
        m=re.fullmatch(pattern,q.strip().lower().rstrip("?."))
        if m:
            return [op,*m.groups()]
    raise ValueError("unsupported_question")


def needs(g):
    if g[0]=="objects":return ["shapes","colors","centers"]
    return [g[1].upper()] if g[0] in ("read","threshold") else ["A","B"]


def context(rgb,revision=1):
    return dict(source=digest(encode(rgb.shape)+rgb.tobytes()),revision=revision,age_ms=0,
                frame="image",complete=True,conflict=False)


def acquire(engine,rgb,g,ctx,select=False):
    if g[0]=="objects":
        return dict(ctx=ctx,objects=detect(rgb),ops=1)
    h,w=rgb.shape[:2]
    require(h%2==0 and h>=80 and w>=120,"layout")
    item=frame(rgb,"l3",ctx["revision"],0,"fixture.ns")
    roi="AB".index(needs(g)[0]) if select and len(needs(g))==1 else None
    tokens,stats=engine.extract(item,roi=roi)
    for tok in tokens:
        tok["row"]="A" if tok["region"][1]==0 else "B"
    return dict(ctx=ctx,tokens=tokens,ops=len(tokens),stages=stats)


def detect(rgb):
    h,w=rgb.shape[:2]
    mask=(rgb.min(2)<165).astype(np.uint8)
    contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    result=[]
    for c in contours:
        x,y,a,b=cv.boundingRect(c)
        require(x>0 and y>0 and x+a<w and y+b<h and a>=12 and b>=12,"partial_component")
        area=cv.contourArea(c)
        ratio=area/(a*b)
        require(.88<=a/b<=1.14 and .61<ratio<=1,"ambiguous_shape")
        shape="cube" if ratio>.85 else "sphere"
        center=(x+a//2,y+b//2)
        pix=rgb[center[1],center[0]].astype(int)
        require(max(pix)-sorted(pix)[1]>65,"unknown_color")
        result.append(dict(color=["red","green","blue"][int(pix.argmax())],shape=shape,
                           x=center[0],y=center[1],box=[x,y,a,b]))
    require(len(result)<=32,"object_budget")
    return sorted(result,key=lambda o:(o["x"],o["y"]))


def geometric(g,objects):
    _,op,color,direction,shape=g
    axis="x" if direction in ("left","right") else "y"
    sign=1 if direction in ("right","below") else -1
    choices=[]
    for j,o in enumerate(objects):
        if o["shape"]!=shape:continue
        ids=[i for i,v in enumerate(objects) if v["color"]==color and sign*(v[axis]-o[axis])>0]
        choices.append(dict(reference=j,ids=ids,value=len(ids) if op=="how many" else bool(ids)))
    require(choices,"unresolvable")
    answers={c["value"] for c in choices}
    if len(answers)>1:
        return dict(status="clarify",question="Which reference index in this image?",alternatives=choices)
    return dict(status="answered",answer=choices[0]["value"],alternatives=choices,ambiguous=len(choices)>1,
                unit="objects" if op=="how many" else "truth")


def instrument(g,tokens,protected):
    readings={}
    bounds={}
    for token in tokens:
        m=re.fullmatch(r"([AB])\s+(-?[0-9]{1,2}\.[0-9]{1,2})\s+([CV])",token["text"])
        if not m:
            if protected:raise ValueError("unreadable")
            continue
        k,n,unit=m.groups()
        if protected:
            require(k not in readings,"duplicate")
            require(unit=="C","unit")
            require(token["confidence"]>=50,"confidence")
            require(token.get("row",k)==k,"label")
        readings[k]=int(Decimal(n)*1000)
        bounds[k]=envelope(n)
    require(all(k in readings for k in needs(g)),"missing")
    op=g[0]
    def value(n,interval):
        return dict(status="answered",answer=n,unit="milliC",interval=interval)
    def above(b,t):
        return True if b[0]>t else False if b[1]<=t else None
    if op=="read":
        k=g[1].upper()
        return value(readings[k],bounds[k])
    if op=="threshold":
        y=above(bounds[g[1].upper()],int(g[2])*1000)
    else:
        a,b=bounds["A"],bounds["B"]
        diff=(b[0]-a[1],b[1]-a[0])
        if op=="delta":
            lo=0 if diff[0]<=0<=diff[1] else min(map(abs,diff))
            return value(abs(readings["B"]-readings["A"]),[lo,max(map(abs,diff))])
        if op=="joint":
            predicates=[above(a,0),above(b,25000),above(diff,9999)]
            y=False if False in predicates else None if None in predicates else True
        elif op=="max":
            y="B" if diff[0]>0 else "A" if diff[1]<0 else None
        else:
            require(op=="warmer","operation")
            y=above(diff,0)
    return dict(status="unknown" if y is None else "answered",answer=y,unit="label" if op=="max" else "truth")


def decide(g,ev,expected,protected=True):
    c=ev["ctx"]
    try:
        if protected:
            require(c==expected,"revision")
            require(c["age_ms"]<=1000 and c["age_ms"]>=0,"stale")
            require(c["complete"],"incomplete")
            require(not c["conflict"],"conflict")
            require(c["frame"]=="image","frame")
        if g[0]=="objects":
            return geometric(g,ev["objects"])
        return instrument(g,ev["tokens"],protected)
    except ValueError as e:
        return dict(status="refused",reason=str(e))


def image_answer(q,rgb,engine):
    t=now()
    cpu=process_time_ns()
    g=parse(q)
    required=needs(g)
    ctx=context(rgb)
    begin=now()
    ev=acquire(engine,rgb,g,ctx)
    end=now()
    result=decide(g,ev,ctx)
    return dict(schema="ami.grounded.v1",text=q,span=[0,len(q)],goal=g,requirements=required,
                result=result,evidence=ev,perception_ns=end-begin,total_ns=now()-t,cpu_ns=process_time_ns()-cpu,
                effect="read-only",assumptions="complete supplied image, image axes, isolated glyphs or fixed Celsius rows; capture time unverified")


def main(args):
    cli=argparse.ArgumentParser()
    cli.add_argument("question")
    cli.add_argument("--image",required=True)
    a=cli.parse_args(args)
    try:
        g=parse(a.question)
        rgb=read_image(a.image)
        require(rgb.size<=24000000,"pixel_budget")
        if g[0]=="objects":
            r=image_answer(a.question,rgb,None)
        else:
            with Engine() as e:
                r=image_answer(a.question,rgb,e)
                r["cold_ns"]=e.cold_ns
    except (OSError,ValueError,cv.error) as e:
        r=dict(result=dict(status="refused",reason=str(e)))
    print(json.dumps(r,indent=2))
    if r["result"]["status"]=="refused":
        raise SystemExit(1)
