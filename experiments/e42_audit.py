"""Cross-check raw outputs, outcomes and placement independently of the report."""
import ast
import b1
import json
import re
import sys
from fractions import Fraction
from collections import Counter
from e42 import STUDY,MODELS,DOC
from e42_review import rows


def check(ok,context):
    if not ok:
        raise ValueError(context)


def interpret(scene,steps):
    # List comprehension interpreter, also used to check the official ceiling.
    objects=scene["objects"]
    values=[]
    for op,refs,params in steps:
        args=[values[i] for i in refs]
        field=op.split("_")[-1]
        if op=="scene":
            v=list(range(len(objects)))
        elif op.startswith("filter_"):
            v=[j for j in args[0] if objects[j][field]==params[0]]
        elif op=="unique":
            if len(args[0])!=1:
                return None
            v=args[0][0]
        elif op.startswith("query_"):
            v=objects[args[0]][field]
        elif op=="relate":
            v=scene["relationships"][params[0]][args[0]]
        elif op.startswith("same_"):
            v=[j for j,o in enumerate(objects) if j!=args[0] and o[field]==objects[args[0]][field]]
        elif op in ("union","intersect"):
            v=[j for j in range(len(objects)) if (any if op=="union" else all)(j in a for a in args)]
        elif op in ("count","exist"):
            v=(len if op=="count" else bool)(args[0])
        elif op.startswith("equal_"):
            v=args[0]==args[1]
        elif op in ("greater_than","less_than"):
            v=args[0]>args[1] if op=="greater_than" else args[0]<args[1]
        else:
            raise ValueError(op)
        values.append(v)
    return str(v) if type(v)!=bool else "yes" if v else "no"


def independent(words,native=False):
    if len(words)!=6 or words[::3]!=["A","B"] or words[2::3]!=["C","C"]:
        return "refuse"
    def ends(s):
        h=Fraction(1,2*10**len(s.partition(".")[2]))
        return Fraction(s)-h,Fraction(s)+h
    pattern=r"-?[0-9]+(?:\.[0-9]{1,6})?" if native else r"-?[0-9]{1,2}\.[0-9]{1,2}"
    if not all(re.fullmatch(pattern,x) for x in words[1::3]):
        return "refuse"
    outcomes=[(a>0,b>25,b-a>=10) for a in ends(words[1]) for b in ends(words[4])]
    predicates=list(zip(*outcomes))
    return "false" if any(not any(p) for p in predicates) else "true" if all(map(all,predicates)) else "unknown"


def audit(path):
    cases,_,table,sessions=rows(path)
    report=json.loads((path/"review.json").read_bytes())
    models=json.loads((DOC/"e42-models.json").read_bytes())["models"]
    counts=Counter()
    check(len(set(c["group"] for n,c in cases.items() if "scene" in c and not n.startswith("follow")))==80,"groups")
    for name,c in cases.items():
        if "ref" in c:
            check(interpret(c["scene"],c["ref"])==c["gold"],name)
            counts["ceiling"]+=1
    for tag in sessions:
        if "-" not in tag:
            continue
        mode,k=tag.split("-")
        log=(path/(tag+".log")).read_text(errors="replace")
        n=dict(g=35,x=26,q=29,s=25)[k]
        check((f"offloaded {n}/{n} layers to GPU" if mode=="gpu" else "-ngl 0") in log,tag)
        if k in "gx":
            check("CLIP using "+("CUDA0" if mode=="gpu" else "CPU")+" backend" in log,tag)
        counts["verified_sessions"]+=1
    for label,rr in table.items():
        pop,tag,arm=label.split(".")
        answers=[]
        for r in rr:
            c=cases[r["case"]]
            if tag!="native":
                mode,k=tag.removesuffix("-repeat").split("-")
                check(r["model"]==models[MODELS[k]]["digest"] and (r["vram"]>0)==(mode=="gpu"),label)
                counts["inferences"]+=1
            if "words" in c:
                gold="refuse" if c["variant"]=="occlusion" else independent(c["words"])
                if tag=="native":
                    tokens=r["record"]["tokens"]
                    y=independent(" ".join(t["text"] for t in tokens).split(),True)
                    if any(t["confidence"]<50 for t in tokens):
                        y="refuse"
                    check(y==r["y"],(label,r["case"],y,r["y"]))
                    counts["protected"]+=1
                elif arm=="ocr" and r["state"]!="failed":
                    lines=r["response"].strip().splitlines()
                    y=independent(r["response"].split()) if len(lines)==2 and len(lines[0].split())==3 else "refuse"
                    check(r["y"]==y,(label,r["case"]))
                    counts["A1"]+=1
            else:
                gold=c["gold"]
                if arm=="math" and r["state"]=="executed":
                    expr=json.loads(r["response"])["expr"]
                    check(str(b1.arithmetic(ast.parse(expr.strip(),mode="eval").body))==r["y"],label)
                    counts["arithmetic"]+=1
                if r.get("steps") and r["state"]!="failed":
                    p,neg=r["steps"]
                    y=interpret(c["scene"],p)
                    if neg and y:
                        y={"yes":"no","no":"yes"}[y]
                    check(y==r["y"],label)
                    counts["delegations"]+=1
            check(gold==r["gold"],label)
            answers.append(r["y"]==gold)
        check(sum(answers)==report["arms"][label]["correct"],label)
    check(counts["inferences"]==1236 and counts["protected"]==144 and counts["ceiling"]==72,"totals")
    print(dict(counts))


if __name__=="__main__":
    audit(STUDY/str(int(sys.argv[1])))
