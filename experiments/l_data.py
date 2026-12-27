"""Evaluator-only panels, never imported for fitting."""
import re
import b1
from language import goal,LEX
from m314_store import encode,digest


def rank(k):
    return digest(encode(["L12",k]))


def lift(steps):
    # Recognize exactly the linear subset. All dependencies must be immediate.
    if steps[0]!=("scene",[],[]) or any(a!=[i] for i,(_,a,_) in enumerate(steps[1:])):
        return None
    filters={}
    ref=None
    link=""
    unique=False
    for op,_,p in steps[1:-1]:
        if op=="unique" and not unique:
            unique=True
        elif op=="relate" and unique and not link:
            ref,filters,link,unique=filters,{},p[0],False
        elif op.startswith("filter_") and not unique and op[7:] not in filters:
            filters[op[7:]]=p[0]
        else:
            return None
    op=steps[-1][0]
    if op in ("count","exist") and not unique:
        return goal(op,filters,link,ref)
    if op.startswith("query_") and unique:
        return goal(op[6:],filters,link,ref)


def external():
    b1.prepare("clevr")
    g=b1.groups("clevr","val")
    old=set()
    for tier in ("regression","milestone"):
        old.update(b1.choose("clevr",tier,b1.registry("clevr"),g,set())[0])
    for key,n in [(98410,192),("a4",256),("a41",320),("e42",80)]:
        old.update(sorted(g.keys()-old,key=lambda k:digest(encode(["clevr",key,k] if key==98410 else [key,k])))[:n])
    if len(old)!=1136:
        raise ValueError("panel drift")
    keys=sorted(g.keys()-old,key=rank)
    broad=[]
    simple=[]
    for i,k in enumerate(keys[:512]):
        for s,q in sorted(g[k],key=lambda x:rank(x[1]["question_index"])):
            p=b1.plan(q["program"])
            v=lift(p)
            if i>=128 and (not v or not v["relation"] or v["op"] not in ("count","exist")):
                continue
            if b1.execute(s["objects"],s["relationships"],p)!=q["answer"]:
                raise ValueError("reference drift")
            (broad if i<128 else simple).append(dict(group=k,scene=dict(objects=s["objects"],relationships=s["relationships"]),
                q=q["question"],family=q["question_family_index"],gold=q["answer"],goal=v,program=p))
            break
        if len(simple)==48:
            break
    return broad,simple,i+1


def scan(text):
    # SCAN primitives plus compositional ordering and repetition.
    if len(text)>180:
        raise ValueError("budget")
    for link in (" after "," and "):
        if link in text:
            a,b=text.split(link,1)
            return scan(a)+scan(b) if link==" and " else scan(b)+scan(a)
    words=text.split()
    n={"twice":2,"thrice":3}.get(words[-1],1)
    if n>1:
        words.pop()
    if words[0] not in ("walk","run","look","jump","turn"):
        raise ValueError("primitive")
    act=[] if words[0]=="turn" else ["I_"+words[0].upper()]
    rest=words[1:]
    if not rest and act:
        return act*n
    if not rest or rest[-1] not in ("left","right"):
        raise ValueError("direction")
    turn=["I_TURN_"+rest[-1].upper()]
    return {() : turn+act,("around",):(turn+act)*4,("opposite",):turn*2+act}[tuple(rest[:-1])]*n


def transfer():
    b1.prepare("scan")
    m=b1.registry("scan")
    train=set(b1.groups("scan",m["development"]))
    test=b1.groups("scan",m["evaluation"])
    old=set(b1.choose("scan","milestone",m,test,train)[0])
    keys=sorted(test.keys()-train-old,key=rank)[:128]
    return dict(n=len(keys),manifest=digest(encode(keys)),correct=sum(" ".join(scan(k))==test[k][0][1] for k in keys))
