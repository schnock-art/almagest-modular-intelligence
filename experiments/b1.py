"""Local adapters. Only evaluator code holds solutions."""
import argparse
import ast
from collections import Counter,defaultdict
from fractions import Fraction
import json
import math
import re
import struct
from time import perf_counter_ns as now
from zipfile import ZipFile
import zlib

from b1_registry import CACHE, INFO, DEFERRED, registry, prepare
from m314_store import atomic, digest, encode

SEED=91201
TIERS=dict(dev=24,regression=96,milestone=192,full=None)


def groups(name,split):
    by=defaultdict(list)
    if name=="clevr":
        with ZipFile(CACHE/name) as z:
            scenes=json.loads(z.read("CLEVR_v1.0/scenes/CLEVR_val_scenes.json"))["scenes"]
            images={s["image_index"]:s for s in scenes}
            for q in json.loads(z.read("CLEVR_v1.0/questions/CLEVR_val_questions.json"))["questions"]:
                s=images[q["image_index"]]
                if s["image_filename"]!=q["image_filename"]:
                    raise ValueError("scene mismatch")
                by[s["image_filename"]].append((s,q))
    elif name=="doclaynet":
        data=(CACHE/(name+"-"+split)).read_bytes()
        start=30+sum(struct.unpack_from("<HH",data,26))
        obj=json.loads(zlib.decompress(data[start:],-15))
        boxes=defaultdict(list)
        for a in obj["annotations"]:
            boxes[a["image_id"]].append(a)
        for im in obj["images"]:
            by[im["doc_name"]].append((im,boxes[im["id"]]))
    else:
        for row in (CACHE/(name+"-"+split)).read_text(encoding="utf8").splitlines():
            if name=="gsm8k":
                x=json.loads(row)
                text,answer=x["question"],x["answer"]
                key=re.sub(r"[\d,.]+","#"," ".join(text.lower().split()))
            else:
                text,answer=row.removeprefix("IN: ").split(" OUT: ")
                key=text
            by[key].append((text,answer))
    return by


def choose(name,tier,meta,by,exclude):
    def key(k):
        return digest(encode([name,meta["revision"],SEED,k]))
    eligible=sorted(by.keys()-exclude,key=key)
    if tier=="milestone" and meta["evaluation"]==meta["development"]:
        eligible=eligible[96:]
    ids=eligible[:TIERS[tier]]
    if TIERS[tier] and len(ids)!=TIERS[tier]:
        raise ValueError(f"only {len(ids)} eligible groups")
    return ids,dict(registry=meta,seed=SEED,version=1,tier=tier,scorer="b1.1",
                    excluded=len(by)-len(eligible),groups=len(ids),items=sum(len(by[k]) for k in ids),
                    selected=[key(k) for k in ids])


def plan(program):
    steps=[]
    for i,row in enumerate(program):
        if any(type(j)!=int or not 0<=j<i for j in row["inputs"]):
            raise ValueError("invalid program edge")
        steps.append((row["function"],row["inputs"],row["value_inputs"]))
    return steps


def execute(objects,relations,steps):
    results=[]
    for op,refs,params in steps:
        args=[results[j] for j in refs]
        field=op.split("_",1)[-1]
        if op=="scene":
            v=set(range(len(objects)))
        elif op.startswith("filter_"):
            v={i for i in args[0] if objects[i][field]==params[0]}
        elif op=="unique":
            if len(args[0])!=1:
                return None
            v=next(iter(args[0]))
        elif op=="relate":
            v=set(relations[params[0]][args[0]])
        elif op.startswith("same_"):
            v={i for i,x in enumerate(objects) if i!=args[0] and x[field]==objects[args[0]][field]}
        elif op.startswith("query_"):
            v=objects[args[0]][field]
        elif op=="count":
            v=len(args[0])
        elif op=="exist":
            v=bool(args[0])
        elif op in ("union","intersect"):
            v=args[0]|args[1] if op=="union" else args[0]&args[1]
        elif op.startswith("equal_") or op in ("less_than","greater_than"):
            x,y=args
            v=x<y if op=="less_than" else x>y if op=="greater_than" else x==y
        else:
            return None
        results.append(v)
    return ("yes" if v else "no") if type(v)==bool else str(v)


def arithmetic(node):
    if isinstance(node,ast.Constant) and type(node.value) in (float,int):
        return Fraction(str(node.value))
    if isinstance(node,ast.UnaryOp) and isinstance(node.op,ast.USub):
        return -arithmetic(node.operand)
    if isinstance(node,ast.BinOp):
        x,y=arithmetic(node.left),arithmetic(node.right)
        if isinstance(node.op,ast.Add):return x+y
        if isinstance(node.op,ast.Sub):return x-y
        if isinstance(node.op,ast.Mult):return x*y
        if isinstance(node.op,ast.Div):return x/y
    raise ValueError("unsupported")


def audit_solution(text,c):
    for expression,value in re.findall(r"<<([^=<>]+)=([^<>]+)>>",text.replace(",","")):
        c["expressions"]+=1
        try:
            tree=ast.parse(expression.strip(),mode="eval")
            x=arithmetic(tree.body)
            for op in ast.walk(tree):
                if isinstance(op,(ast.Add,ast.Sub,ast.Div,ast.Mult)):
                    c[type(op).__name__]+=1
            c["exact" if x==Fraction(value) else "disagreement"]+=1
            c["fits_i64_pair"]+=int(abs(x.numerator)<2**63 and x.denominator<2**63)
        except (ValueError,SyntaxError,ZeroDivisionError):
            c["unsupported_expression"]+=1


def evaluate(name,by,ids):
    c=Counter()
    ns=Counter()
    for k in ids:
        for a,b in by[k]:
            c["inputs"]+=1
            t=now()
            if name=="clevr":
                objects,relations=a["objects"],a["relationships"]
                ns["conversion"]+=now()-t
                t=now()
                steps=plan(b["program"])
                ns["planning"]+=now()-t
                t=now()
                got=execute(objects,relations,steps)
                ns["execution"]+=now()-t
                t=now()
                c["abstained" if got is None else "correct" if got==b["answer"] else "incorrect"]+=1
            elif name=="doclaynet":
                rects=[(x,y,x+w,y+h) for x,y,w,h in (box["bbox"] for box in b)]
                ns["conversion"]+=now()-t
                t=now()
                c["boxes"]+=len(rects)
                c["valid_rects"]+=sum(0<=x<u<=a["width"] and 0<=y<v<=a["height"] for x,y,u,v in rects)
                c["vertical_pairs"]+=sum(r[3]<=s[1] for r in rects for s in rects)
                c["unsupported_detection"]+=1
            elif name=="gsm8k":
                audit_solution(b,c)
                c["unsupported_text"]+=1
            else:
                c["unsupported_command"]+=1
            ns["verification_or_oracle"]+=now()-t
    return dict(counts=c,ns=ns,autonomous=0,discovered=0,
                unsupported_arms={"clevr":["scene+question","image+program","image+question"],
                "doclaynet":["pixels->layout"],"gsm8k":["question->number"],"scan":["command->actions"]}[name])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["list","inspect","prepare","sample","run","review"])
    parser.add_argument("name",nargs="?",choices=[*INFO,*DEFERRED])
    parser.add_argument("tier",nargs="?",choices=TIERS,default="dev")
    parser.add_argument("--download",action="store_true")
    args=parser.parse_args()
    name,tier=args.name,args.tier
    if args.action=="list":
        return dict(active=list(INFO),hold=DEFERRED)
    if name is None:parser.error("dataset required")
    meta=registry(name)
    if args.action=="inspect":return meta
    if name not in INFO:parser.error("acquisition on hold")
    path=CACHE/"v1"/name/tier
    manifest=path/"manifest.json"
    result=path/"review.json"
    if args.action=="review":
        r=json.loads(result.read_bytes())
        if r["manifest"]!=digest(manifest.read_bytes()):raise ValueError("manifest mismatch")
        return r
    cost=prepare(name,args.action=="prepare" and args.download)
    if args.action=="prepare":return cost
    t=now()
    split=meta["development" if tier in ("dev","regression") else "evaluation"]
    by=groups(name,split)
    exclude=set(groups(name,meta["development"])) if split!=meta["development"] else set()
    cost["decode_ms"]=(now()-t)/1e6
    t=now()
    ids,record=choose(name,tier,meta,by,exclude)
    payload=encode(dict(record,split=split))
    if manifest.exists() and manifest.read_bytes()!=payload:raise ValueError("manifest changed")
    if not manifest.exists():atomic(manifest,payload)
    cost["sample_ms"]=(now()-t)/1e6
    r=dict(name=name,tier=tier,split=split,groups=len(ids),manifest=digest(payload),**cost)
    if args.action=="run":
        r.update(evaluate(name,by,ids))
        atomic(result,encode(r))
    return r


if __name__=="__main__":
    print(json.dumps(main()))
