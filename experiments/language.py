"""Opt-in L1 goal compiler. Only finite scene predicates reach B1."""
import argparse
import json
from pathlib import Path
import re
from fractions import Fraction
from time import perf_counter_ns as now
from a3_external import LEX,ALIAS
from b1 import execute
from m314_store import digest,encode

VOC={w:k for k,vs in LEX.items() for w in vs}
REL={"left":("x",-1),"right":("x",1),"front":("y",1),"behind":("y",-1)}
GOALS=dict(count="integer",exist="truth",none="truth",color="color",shape="shape",
           size="size",material="material")
PORTS={k:"b1."+k for k in GOALS}
LINK=r"\b(?:to (?:the )?|on (?:the )?|in )?(left|right|front|behind)(?: of)?\b"
START=[("count",r"how many|count(?: the number of)?|what (?:is|are) the number of"),
       ("none",r"are there no|is there no"),
       ("exist",r"are there(?: any)?|is there(?: a| an)?|do you see(?: any)?|does there exist"),
       *[(k,rf"what {k} is|what is the {k} of|which {k} is") for k in LEX]]
UNITS={"m":("length",100),"cm":("length",1),"s":("time",1),"min":("time",60)}


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def evidence(doc):
    require(type(doc)==dict and doc.get("schema")=="ami.scene.v1","invalid_schema")
    obs=doc.get("observation")
    require(type(obs)==str and 0<len(obs)<=100,"missing_observation")
    require(doc.get("frame")=="table","frame_mismatch")
    objs=doc.get("objects")
    require(type(objs)==list and 0<len(objs)<=32,"missing_objects")
    for o in objs:
        require(type(o)==dict and type(o.get("id"))==str and 0<len(o["id"])<=64,"missing_id")
        require(all(type(o.get(k))==int and abs(o[k])<=100000 for k in ("x","y")),"coordinate")
        require(all(k not in o or o[k] in vs for k,vs in LEX.items()),"attribute")
    require(len({o["id"] for o in objs})==len(objs),"duplicate_id")
    rel={r:[[j for j,b in enumerate(objs) if d*(b[k]-a[k])>0] for a in objs]
         for r,(k,d) in REL.items()}
    return dict(objects=objs,relationships=rel,source=obs,sha256=digest(encode(doc)))


def noun(text):
    attrs={}
    for t in text.split():
        if t in "the a an any all objects object things thing are is there that which located positioned".split():
            continue
        t=t.removesuffix("s")
        t=ALIAS.get(t,t)
        require(t in VOC,"unsupported_word")
        k=VOC[t]
        require(k not in attrs,"inconsistent")
        attrs[k]=t
    require(attrs or re.search(r"\b(?:things?|objects?)\b",text),"incomplete")
    return attrs


def goal(op,target,relation="",reference=None):
    return dict(schema="ami.goal.v1",op=op,result=GOALS.get(op),target=target,
                relation=relation,reference=reference)


def parse(q):
    require(type(q)==str and 0<len(q)<=256,"input_length")
    t=" ".join(q.lower().rstrip("?. ").split())
    for op,pattern in START:
        m=re.match("(?:"+pattern+r")\s+",t)
        if m:
            parts=re.split(LINK,t[m.end():])
            require(len(parts)<=3,"unsupported_nesting")
            return goal(op,noun(parts[0]),*( (parts[1],noun(parts[2])) if len(parts)==3 else () ))
    raise ValueError("unsupported_goal")


def plan(g,s,ports=PORTS):
    require(type(g)==dict and set(g)==set(goal("count",{})) and g["schema"]=="ami.goal.v1","invalid_schema")
    op=g["op"]
    require(type(op)==str and op in GOALS and GOALS[op]==g["result"],"result_type")
    require(op in ports,"capability_unavailable")
    r=g["relation"]
    require(type(r)==str and (not r or r in REL) and (g["reference"] is not None)==bool(r),"reference_type")
    steps=[("scene",[],[])]
    def add(name,*v):
        steps.append((name,[len(steps)-1],list(v)))
    def filters(attrs):
        require(type(attrs)==dict,"argument_type")
        for k,v in sorted(attrs.items()):
            require(k in LEX and v in LEX[k],"attribute_type")
            require(all(k in o for o in s["objects"]),"missing_evidence")
            add("filter_"+k,v)
    if r:
        filters(g["reference"])
        add("unique")
        add("relate",r)
    filters(g["target"])
    if op in LEX:
        require(all(op in o for o in s["objects"]),"missing_evidence")
        add("unique")
        add("query_"+op)
    else:
        add("exist" if op=="none" else op)
    return steps


def solve(g,s,ports=PORTS,validate=False):
    steps=plan(g,s,ports)
    objs=s["objects"]
    candidates=[]
    def matches(attrs):
        return [j for j,o in enumerate(objs) if all(o[k]==v for k,v in attrs.items())]
    def answer(program):
        y=execute(objs,s["relationships"],program)
        if g["op"]=="none":
            return {"yes":"no","no":"yes"}[y]
        return y
    r=g["relation"]
    refs=matches(g["reference"]) if r else [None]
    require(refs,"unresolvable")
    base=dict(port=ports[g["op"]],steps=steps)
    for j in refs:
        ids=matches(g["target"])
        if r:
            ids=[i for i in ids if i in s["relationships"][r][j]]
        if g["op"] in LEX:
            require(ids,"unresolvable")
            candidates.extend([j,i,objs[i][g["op"]]] for i in ids)
        else:
            candidates.append([j,ids,len(ids) if g["op"]=="count" else bool(ids)^(g["op"]=="none")])
    if len(candidates)>1:
        values=[x[-1] for x in candidates]
        return dict(**base,status="ambiguous",alternatives=candidates,agreement=len(set(values))==1,
                    clarify="Which object index in this observation?",answer=None)
    return dict(**base,status="valid" if validate else "executed",bindings=candidates[0][:2],
                answer=None if validate else answer(steps))


def quantity(q):
    m=re.fullmatch(r"convert (-?[0-9]{1,8}(?:\.[0-9]{1,4})?) ([a-z]+) to ([a-z]+)[?]?",q.lower())
    require(m,"incomplete_quantity")
    x,a,b=m.groups()
    require(a in UNITS and b in UNITS,"unknown_unit")
    require(UNITS[a][0]==UNITS[b][0],"dimension")
    return dict(goal="convert",dimension=UNITS[a][0],value=x,source=a,target=b,
                answer=str(Fraction(x)*UNITS[a][1]/UNITS[b][1]))


def ask(q,doc=None,action="execute"):
    start=now()
    out=dict(text=q)
    try:
        if q.lower().startswith("convert "):
            out.update(quantity(q),status="executed")
        else:
            g=json.loads(q) if action=="validate" else parse(q)
            out.update(goal=g)
            if action=="interpret":
                out.update(status="interpreted")
            else:
                s=evidence(doc)
                out.update(observation=s["source"],digest=s["sha256"])
                out.update(solve(g,s,validate=action=="validate"))
    except (ValueError,RecursionError) as e:
        out.update(status="refused",reason=str(e))
    out["ns"]=now()-start
    return out


def main(args):
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["interpret","validate","execute","clarify","alternatives","explain"])
    p.add_argument("request")
    p.add_argument("--scene",type=Path)
    a=p.parse_args(args)
    doc=json.loads(a.scene.read_bytes()) if a.scene else None
    print(json.dumps(ask(a.request,doc,a.action),indent=2))
