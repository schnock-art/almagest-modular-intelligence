"""Independent follow-up audit, including changed scenes and negative controls."""
import json
import sys
from copy import deepcopy
from l_open import PATH,rules
from l_eval import BAD
from l_audit import oracle,check
from e42_audit import interpret
from m314_store import read,digest,encode,atomic


def verify():
    report=json.loads((PATH/"report.json").read_bytes())
    key=report["key"]
    cases,_=read(PATH/"cases",key)
    raw=(PATH/"pred").read_bytes()
    check(digest(raw)==read(PATH/"window",key)[1])
    pred=json.loads(raw)
    check(len(set(c["group"] for c in cases))==64)
    check(encode([c["q"] for c in cases])==(PATH/"questions").read_bytes())
    results={}
    for tag in ["lexical",*pred]:
        exact=success=changed=defined=agree=0
        for i,c in enumerate(cases):
            g=rules(c["q"]) if tag=="lexical" else pred[tag]["proposals"][i]
            exact+=g==c["goal"]
            success+=oracle(g,c["scene"])==[c["gold"]]
            for j in range(3):
                s=deepcopy(c["scene"])
                rel=s["relationships"]
                if j<2:
                    a,b=[("left","right"),("behind","front")][j]
                    rel[a],rel[b]=rel[b],rel[a]
                else:
                    for o in s["objects"]:
                        o["color"]="blue" if o["color"]=="red" else "red"
                expected=interpret(s,c["program"])
                if expected is not None:
                    defined+=1
                    changed+=expected!=c["gold"]
                    agree+=oracle(g,s)==[expected]
        check([exact,success]==report["totals"][tag][:2])
        results[tag]=dict(valid=defined,changed=changed,agreed=agree)
    proposed=0
    for q in BAD:
        try:
            rules(q)
            proposed+=1
        except ValueError:
            pass
    results["lexical_ood_proposals"]=proposed
    atomic(PATH/"audit.json",encode(results))
    print(results)


if __name__=="__main__":
    verify()
