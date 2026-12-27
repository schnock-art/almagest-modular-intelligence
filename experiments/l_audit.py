"""Independent denotation audit and post-hoc ambiguity, transfer and schema probes."""
import itertools
import json
import sys
from time import perf_counter_ns as now
from m314_store import read,encode,digest,atomic,BASE
from l_study import panels
from l_learn import training,combinations,held,label
from l_eval import generated
from language import solve,PORTS
from e42_audit import interpret


def check(ok):
    if not ok:
        raise ValueError("independent audit mismatch")


def oracle(g,s):
    # Direct enumeration, no B1 program or planner.
    objs=s["objects"]
    def match(o,d):
        return all(o[k]==v for k,v in d.items())
    j=[i for i,o in enumerate(objs) if match(o,g["reference"])]
    out=[]
    for ref in j:
        ids=s["relationships"][g["relation"]][ref]
        n=sum(match(objs[i],g["target"]) for i in ids)
        out.append(str(n) if g["op"]=="count" else "yes" if (g["op"]=="exist")==bool(n) else "no")
    return out


def ambiguity(rows):
    report={}
    for k in (1,2,32):
        start=now()
        right=wrong=clarify=miss=0
        for g,s,values in rows:
            candidates=values[:k]
            if len(set(candidates))>1:
                clarify+=1
            else:
                right+=sum(v==candidates[0] for v in values)
                wrong+=sum(v!=candidates[0] for v in values)
            miss+=len(values)-len(candidates)
        report[k]=dict(correct_bindings=right,wrong_bindings=wrong,clarify=clarify,omitted=miss,ns=now()-start)
    return report


def audit(path):
    broad,simple,*_=panels(path)
    report=json.loads((path/"review.json").read_bytes())
    raw=json.loads((path/"pred").read_bytes())
    for c in broad+simple:
        check(interpret(c["scene"],c["program"])==c["gold"])
    train=training()
    stress=generated()
    check(not {q for q,t in train}.intersection(c["q"] for c in stress))
    check(all(not held(t) for q,t in train))
    allowed=[label(t) for t in combinations()]
    possible=sum(c["goal"] in allowed for c in simple)
    valid=0
    for c in stress:
        for s,y in c["worlds"]:
            check(oracle(c["goal"],s)==[y])
            check(solve(c["goal"],s,{k:"renamed."+k for k in PORTS})["answer"]==y)
            valid+=1
    rows=[]
    for tag,data in raw.items():
        if tag.endswith("-flat"):
            continue
        check(digest((path/(tag+".npz")).read_bytes())==report["fit"][tag]["sha"])
        offset=0
        for panel,pop in [("stress",stress),("simple",simple),("broad",broad)]:
            correct=accepted=exact=0
            for c,(g,p) in zip(pop,data["pred"][offset:offset+len(pop)],strict=True):
                values=oracle(g,c["scene"])
                if len(values)==1:
                    accepted+=1
                    correct+=int(values[0]==c["gold"])
                    exact+=g==c["goal"]
                if len(values)>1 and panel=="simple" and tag=="17":
                    rows.append((g,c["scene"],values))
            check([exact,correct,accepted]==report["summary"][tag][panel]["total"][:3])
            offset+=len(pop)
    key=(path/"l2key").read_text()
    for arm,n in [("teacher_samples",24),("test",96)]:
        warm,rr=read(path/arm,key)
        check(len(rr)==n and all(r["model"]==warm["model"] and r["vram"]>0 for r in rr))
    out=dict(representable=possible,worlds=valid,ambiguous=len(rows),agreement=sum(len(set(v))==1 for g,s,v in rows),
             alternatives=ambiguity(rows))
    atomic(path/"audit.json",encode(out))
    print(out)


if __name__=="__main__":
    audit(BASE/"language"/str(int(sys.argv[1])))
