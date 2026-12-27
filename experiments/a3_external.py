"""Fresh B1 groups. Only the scoring functions see the upstream answers."""
import re
from time import perf_counter_ns as now
from b1 import choose,groups,plan,execute
from b1_registry import registry,prepare
from m314_store import digest,encode
from a3_tasks import clause,oracle

# Public attribute vocabulary. No memorised questions or scene programs.
LEX={"color":"gray red blue green brown purple cyan yellow".split(),
     "shape":"cube sphere cylinder".split(),"material":["metal","rubber"],"size":["large","small"]}
ALIAS=dict(grey="gray",tiny="small",big="large",metallic="metal",shiny="metal",
           matte="rubber",block="cube",ball="sphere")


def fresh(name):
    prepare(name)
    meta=registry(name)
    by=groups(name,meta["evaluation"])
    dev=by if name=="clevr" else groups(name,meta["development"])
    exclude=set(choose(name,"regression",meta,dev,set())[0])
    if name!="clevr":
        exclude=set(dev)
    exclude.update(choose(name,"milestone",meta,by,set() if name=="clevr" else set(dev))[0])
    ids=sorted(by.keys()-exclude,key=lambda k:digest(encode([name,98410,k])))[:192]
    return ids,by


def member_sources():
    rows=[]
    for n in range(2,12):
        c=clause("member",[30]+list(range(30,30+n)),"symbol",[],f"inventory-{n}","parts",f"inventory-{n}")
        rows.append(dict(id=str(n),recipe="set",example=c))
    return rows


def interpret(text,objects):
    # Parse only positive existential noun phrases. Attributes form a radix code.
    m=re.fullmatch(r"are there (?:any )?([a-z ]+)\?",text.lower().strip())
    if not m:
        return None
    fields={}
    for word in m[1].split():
        if word in ("objects","things"):
            continue
        token=word.removesuffix("s")
        token=ALIAS.get(token,token)
        attr=next((k for k,v in LEX.items() if token in v),None)
        if not attr or attr in fields:
            return None
        fields[attr]=token
    if not fields:
        return None
    def code(obj):
        result=0
        for attr in sorted(fields):
            result=result*len(LEX[attr])+LEX[attr].index(obj[attr])
        return result
    return clause("member",[code(fields),*map(code,objects)],"symbol",[],"scene","query","visual")


def evaluate(call,clauses):
    p=dict(observation="external",clauses=clauses,budget=32)
    _,answers=call("evaluate",["hybrid",[p]])
    return answers[0]["Ok"]


def clevr(call):
    t=now()
    ids,by=fresh("clevr")
    decode=now()-t
    src=member_sources()
    if call("source",src)["answers"]!=["true"]*len(src):
        raise ValueError("source")
    start=now()
    total=supported=right=supplied=reused=0
    for key in ids:
        for scene,row in by[key]:
            total+=1
            query=interpret(row["question"],scene["objects"])
            if query:
                r=evaluate(call,[query])
                supported+=1
                reused+=int(r["reused"]>0)
                right+=int({"true":"yes","false":"no"}[r["answer"]]==row["answer"])
            # Privileged comparison only after evaluated decision.
            supplied+=int(execute(scene["objects"],scene["relationships"],plan(row["program"]))==row["answer"])
    return dict(groups=len(ids),manifest=digest(encode(ids)),total=total,supported=supported,
                right=right,reused=reused,supplied=supplied,decode_ns=decode,paired_ns=now()-start)


def documents(call,sources):
    ids,by=fresh("doclaynet")
    call("source",sources)
    attempted=ok=skipped=0
    for key in ids:
        for page,boxes in by[key]:
            if len(boxes)<2:
                skipped+=1
                continue
            a,b=[row["bbox"] for row in boxes[:2]]
            clauses=[]
            expected=True
            for axis in (0,1):
                lo=a[axis]
                hi=lo+a[axis+2]
                x=b[axis]+b[axis+2]/2
                if not 0<=lo<=hi<=page[("width","height")[axis]] or not 0<=x<=page[("width","height")[axis]]:
                    break
                # Require exact agreement with supplied order at fixed resolution.
                values=[round(v*100) for v in [x,hi,lo]]
                if min(abs(x-lo),abs(x-hi))<.011:
                    break
                expected &= lo<=x<=hi
                clauses.append(clause("closed",values,"px",[[2,0],[0,1]],f"axis-{axis}","page","layout"))
            if len(clauses)<2:
                skipped+=1
                continue
            attempted+=1
            ok+=evaluate(call,clauses)["answer"]==str(expected).lower()
    return dict(groups=len(ids),attempted=attempted,correct=ok,excluded=skipped,manifest=digest(encode(ids)))
