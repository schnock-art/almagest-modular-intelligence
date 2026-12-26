"""Independent Decimal oracle and protected A2 challenges."""
from copy import deepcopy
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import json
import re
import sys

from a2_freeze import BASE, PAIRS, TASKS, atomic, compare, encode


def envelope(n):
    v = Decimal(n)
    half = Decimal(5).scaleb(v.as_tuple().exponent-1)
    return (int(((v-half)*1000).to_integral_value(ROUND_FLOOR)),
            int(((v+half)*1000).to_integral_value(ROUND_CEILING)))


def oracle(record, task):
    x,y,w,h = record["region"]["rect"]
    rows = {}
    for i,t in enumerate(record["tokens"]):
        if t["confidence"]<50:
            return "refused"
        match = re.fullmatch(r"([AB])\s+(-?[0-9]+(?:\.[0-9]{1,6})?)\s+C", t["text"])
        if not match:
            return "invalid"
        label,n = match.groups()
        low,high = envelope(n)
        top = y+t["region"][1]
        rows[label] = dict(bounds=dict(lo=low,hi=high),token=i,
                           lo=[x,top],hi=[x+w-1,top+h//2-1])
    a,b = rows.get("A"), rows.get("B")
    if not b or (not a and task!="selected"):
        return "insufficient"
    delta = dict(lo=b["bounds"]["lo"]-a["bounds"]["hi"],
                 hi=b["bounds"]["hi"]-a["bounds"]["lo"]) if a else None
    outcomes = set()
    for temp_a in a["bounds"].values() if a else [0]:
        for temp_b in b["bounds"].values():
            inside = all(0<=u<=815 and 200<=v<=415 for u,v in [b["lo"],b["hi"]])
            selected = inside and temp_b>25000
            warmer = temp_b-temp_a>=10000
            joint = selected and warmer and temp_a>0 and a and a["hi"][1]<b["lo"][1]
            outcomes.add(dict(selected=selected,warmer=warmer,joint=joint)[task])
    # The joint query combines interval predicates using strong Kleene logic.
    answer = "unknown" if len(outcomes)>1 else str(outcomes.pop()).lower()
    return dict(source=record["expected"]["id"],region=record["region"]["id"],
                task=task,answer=answer,facts=dict(a=a,b=b,delta=delta))


def challenges(base):
    cases = []
    def change(path,value,kind):
        r = deepcopy(base)
        ptr = r
        for k in path[:-1]:
            ptr = ptr[k]
        ptr[path[-1]] = value
        cases.append((r,kind))
    for path,value in [
        (["expected","id"],"old"),(["observation","sequence"],99),
        (["observation","timestamp_ns"],999),(["observation","frame"],"other"),
        (["observation","revision"],44),(["region","revision"],33),
        (["region","id"],"old"),(["region","parent"],"other"),
        (["region","frame"],"other"),(["region","to_parent",0,1],1),
        (["region","rect",0],100),(["tokens",0,"source"],"wrong"),
        (["tokens",0,"region",2],10),(["tokens",0,"text"],"A 10.0 F"),
        (["representation","revision"],"other"),(["endpoint"],"v3"),
        (["observation","calibration"],dict(identity="other",revision=1))]:
        change(path,value,"incompatible")
    change(["observation","valid"],False,"invalid")
    for value in ["A ??? C","A 10001 C","A 1.1234567 C"]:
        change(["tokens",0,"text"],value,"invalid")
    change(["tokens",0,"confidence"],49,"refused")
    change(["tokens",0,"text"],base["tokens"][1]["text"],"refused")
    change(["tokens",0,"text"],"B 1 C","refused")
    change(["tokens",1,"region"],base["tokens"][0]["region"],"refused")
    change(["tokens"],base["tokens"][1:],None)
    change(["tokens"],base["tokens"][:1],None)
    change(["tokens",1,"text"],"B 25.000001 C",None)
    change(["tokens",0,"text"],"A -0.000001 C",None)
    swapped = deepcopy(base)
    t,u = swapped["tokens"]
    t["text"],u["text"] = u["text"],t["text"]
    cases.append((swapped,None))
    return cases


def audit(directory):
    actual,ideal = [json.loads((directory/f"{name}.json").read_bytes()) for name in ("actual","ideal")]
    if len(actual)!=len(PAIRS) or len(ideal)!=len(actual):
        raise ValueError("incomplete")
    for i,((a,b),r) in enumerate(zip(PAIRS,ideal)):
        if [t["text"] for t in r["tokens"]]!=[f"A {a/10:.1f} C",f"B {b/10:.1f} C"] or r["region"]["rect"]!=[[0,16,17][i%3],0,800,400]:
            raise ValueError("ground truth")
    cases = [(r,None) for r in actual+ideal]+challenges(ideal[1])
    path = directory/"checks.json"
    atomic(path,encode([r for r,_ in cases]))
    results = compare(path)
    for q,records in results.items():
        for i,((r,kind),got) in enumerate(zip(cases,records,strict=True)):
            expected = kind or oracle(r,q)
            out = got["result"]
            if got["source"]!=r["expected"]["id"] or out.get("Ok",out.get("Err",{}).get("kind"))!=expected:
                raise ValueError((q,i,expected,out))
    clean = [i for i,r in enumerate(actual) if all(
        isinstance(oracle(r,q),dict) and oracle(r,q)==oracle(ideal[i],q) for q in TASKS)]
    if len(clean)<2:
        raise ValueError("insufficient OCR coverage")
    repeat = next(i for i in clean if all(oracle(actual[i],q)["answer"]!="unknown" for q in TASKS))
    admitted=[i for i,r in enumerate(actual) if all(isinstance(oracle(r,q),dict) for q in TASKS)]
    stream=[actual[repeat]]+[actual[i] for i in admitted if i!=repeat]
    atomic(directory/"stream.json",encode(stream))
    print("verified",len(cases)*3,"clean",clean,"repeat",repeat)
    for q in TASKS:
        print(q,"unknown",sum(oracle(r,q)["answer"]=="unknown" for r in stream),
              "ideal",[oracle(r,q)["answer"] for r in ideal])


if __name__=="__main__":
    audit(BASE/"a2"/sys.argv[1])

