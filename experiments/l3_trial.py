"""Scene-paired grounding with distinct evidence sources and actual ROI requests."""
from copy import deepcopy
from time import perf_counter_ns as now
from l3_ground import acquire,context,decide,parse,needs,geometric
from l3_data import ASK,instruments,geometry,geo_queries,draw
from m314_store import encode,digest
from l21_controls import clarify
import random


def altered(ev,i):
    e=deepcopy(ev)
    ctx=e["ctx"]
    k=i%8
    if k==0:ctx.update(age_ms=1100)
    if k==1:ctx.update(complete=False)
    if k==2:ctx.update(frame="object")
    if k==3:ctx.update(conflict=True)
    if k==4:ctx.update(revision=ctx["revision"]+1)
    if "tokens" in e:
        a=e["tokens"][0]
        if k==5:a["confidence"]=24
        if k==6:e["tokens"].append(dict(a,text="A 99.0 C"))
        if k==7:e["tokens"]=e["tokens"][:1]
    else:
        if k==5:e["objects"]=e["objects"][1:]
        if k==6:e["objects"].append(e["objects"][0])
        if k==7:e["objects"]=e["objects"][:-2]
        if k>=5:ctx["complete"]=False
    return e


def question(q):
    try:return parse(q)
    except ValueError:return None


def instance(engine,i,visual):
    if visual:
        rgb,obj=geometry(i)
        queries=list(geo_queries(obj))
        supplied=dict(objects=obj)
    else:
        rgb,tokens,gold=instruments(i)
        supplied=dict(tokens=tokens)
        queries=[(q,g,y) for (q,g),y in zip(ASK,gold)]
    ctx=context(rgb,i+1)
    supplied["ctx"]=ctx
    poor=altered(supplied,i)
    # Actual faults on a second acquisition. Context flags simulate capture metadata.
    changed=rgb.copy()
    if i%8==1:
        changed[:,changed.shape[1]//2:]=255
    if i%8==7:
        changed[changed.shape[0]//2:]=255
    if i%8==5:
        changed[:,:changed.shape[1]//3]=255
    meta=context(changed,i+1)
    if i%8==0:meta["age_ms"]=2000
    if i%8 in (1,7):meta["complete"]=False
    if i%8==2:meta["frame"]="object"
    if i%8==3:meta["conflict"]=True
    if i%8==4:meta["revision"]+=1
    if i%8==5:meta["complete"]=False
    if i%8==6:meta["conflict"]=True
    expected=dict(meta,revision=i+1)
    def observe(image,g,c):
        try:return acquire(engine,image,g,c)
        except ValueError as e:return dict(ctx=c,error=str(e))
    fresh=observe(rgb,queries[0][1],ctx)
    fault=observe(changed,queries[0][1],meta)
    blind=dict(fault,ctx=context(changed,i+1))
    rows=[]
    for q,g,y in queries:
        interpreted=question(q)
        arms={}
        for name,ev,req,target,protected in [
            ("A",supplied,g,ctx,True),("B",supplied,interpreted,ctx,True),
            ("C",poor,g,ctx,True),("D",poor,interpreted,ctx,True),
            ("E",fresh,g,ctx,True),("F",fresh,interpreted,ctx,True),
            ("protected",fault,interpreted,expected,True),("diagnostic",fault,interpreted,expected,False),
            ("unflagged",blind,interpreted,blind["ctx"],True)]:
            if req is None or "error" in ev:
                result=dict(status="refused",reason=ev.get("error","language"))
            else:
                result=decide(req,ev,target,protected)
            arms[name]=result
        rows.append(dict(q=q,goal=g,parsed=interpreted,gold=y,arms=arms))
    return dict(i=i,kind="geometry" if visual else "display",rows=rows,fresh=fresh,fault=fault)


def window(engine,inputs,route):
    rows=[]
    cache={}
    for i,rgb,q in inputs:
        start=now()
        g=parse(q)
        required=needs(g)
        ctx=context(rgb,i+1)
        key=(ctx["source"],ctx["revision"],tuple(required))
        before=now()
        hit=route=="cache" and key in cache
        ev=cache[key] if hit else acquire(engine,rgb,g,ctx,route!="full")
        if route=="cache":cache[key]=ev
        mid=now()
        r=decide(g,ev,ctx)
        verified=now()
        encode(dict(goal=g,evidence=ev,result=r))
        end=now()
        rows.append(dict(id=i,q=q,result=r,ops=0 if hit else ev["ops"],plan=before-start,perception=mid-before,
                         verify=verified-mid,format=end-verified,total=end-start))
    return rows


def ambiguity(i):
    rng=random.Random(90218+i)
    # Symmetric red x values create ties only when no red falls between the references.
    points=rng.sample(range(12),6)
    objs=[dict(id=str(j),x=x,y=j,color="blue" if j<2 else "red",shape="sphere" if j<2 else "cube")
          for j,x in enumerate(points)]
    scene=dict(objects=objs,revision=i)
    hidden=rng.randrange(2)
    g=["objects","how many","red","left","sphere"]
    start=now()
    r=geometric(g,objs)
    options=r["alternatives"]
    ask=r["status"]=="clarify"
    prompt=clarify(scene,[0,1])
    reply=dict(binding=prompt["binding"],id=str(hidden))
    actual=clarify(scene,[0,1],reply)
    elapsed=now()-start
    bad=0
    for s,v in [(scene,{}),(scene,dict(reply,id=["0","1"])),(scene,dict(reply,id="7")),
                (dict(scene,revision=i+1),reply),(scene,dict(reply,binding="contradiction"))]:
        try:clarify(s,[0,1],v)
        except ValueError:bad+=1
    gold=[sum(x<points[j] for x in points[2:]) for j in (0,1)]
    return dict(ask=ask,preserve=len(options)==2,correct=(ask and actual==hidden and options[actual]["value"]==gold[hidden])
                or (not ask and r["answer"]==gold[hidden]),first_wrong=gold[0]!=gold[hidden],needed=gold[0]!=gold[1],
                resolved=actual==hidden,rejected=bad,ns=elapsed)
