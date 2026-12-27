"""Private submission format. Evaluator labels stay in a separate file."""
import json
from pathlib import Path
from m314_store import BASE,encode,digest,save,read
from l_interface import strict
from language import evidence,solve,require

STORE=BASE/"l21"/"submissions"


def validate(row):
    require(type(row)==dict and set(row)=={"id","question","scene","goals","answer","expect"},"fields")
    require(all(type(row[k])==str and 0<len(row[k])<=384 for k in ("id","question")),"text")
    require(row["expect"] in ("execute","clarify","refuse"),"expectation")
    goals=row["goals"]
    require(type(goals)==list and len(goals)<=16,"goals")
    s=evidence(row["scene"])
    answers=[solve(g,s) for g in goals]
    if row["expect"]=="execute":
        require(answers and all(a["status"]=="executed" and a["answer"]==row["answer"] for a in answers),"answer")
    else:
        require(row["answer"] is None,"unexpected_answer")
        if row["expect"]=="clarify":
            require(len(goals)>1 or any(a["status"]=="ambiguous" for a in answers),"no ambiguity")
        else:
            require(not goals,"refusal")
    return ({k:row[k] for k in ("id","question","scene")},{k:row[k] for k in ("id","goals","answer","expect")})


def contribute(name):
    require(name,"provide --file panel.jsonl")
    inputs=[]
    references=[]
    ids=set()
    with Path(name).open("rb") as f:
        for line in f:
            require(len(ids)<10000,"population")
            x,y=validate(strict(line))
            require(x["id"] not in ids,"duplicate id")
            ids.add(x["id"])
            inputs.append(x)
            references.append(y)
    require(ids,"empty")
    key=digest(encode([inputs,references]))
    for label,data in [("inputs",inputs),("references",references)]:
        path=STORE/key/label
        if path.exists():
            read(path,key,verify_only=True)
        else:
            save(path,key,data)
    print(key,len(ids))
