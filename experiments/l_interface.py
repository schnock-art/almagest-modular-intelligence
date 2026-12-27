"""User-facing guards around the frozen run 1 language grammar."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from language import ask,require,evidence,solve,quantity
from m314_store import ROOT,encode,digest


def strict(text):
    def object_fields(pairs):
        require(len(dict(pairs))==len(pairs),"duplicate_field")
        return dict(pairs)
    require(len(text)<=65536,"input_budget")
    return json.loads(text,object_pairs_hook=object_fields,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("invalid_number")))


def panel(q,doc,action):
    require(q.lower().rstrip("?")=="does the panel satisfy the joint temperature test","unsupported_goal")
    require(type(doc)==dict and set(doc)=={"schema","observation","time_ns","rows"} and
            doc["schema"]=="ami.display-text.v1","display_contract")
    require(type(doc["time_ns"])==int and doc["time_ns"]>=0,"timestamp")
    require(type(doc["observation"])==str and doc["observation"],"observation")
    rows=doc["rows"]
    require(type(rows)==list and len(rows)==2 and all(type(v)==str and
        re.fullmatch(label+r" -?[0-9]{1,2}\.[0-9]{1,2} C",v) for label,v in zip("AB",rows)),"unit_or_reading")
    out=dict(status="interpreted",observation=doc["observation"],time_ns=doc["time_ns"],
             source="supplied text only",digest=digest(encode(doc)),port="e42.A1",
             constraints=["A > 0 C","B > 25 C","B - A >= 10 C"],uncertainty="half last digit")
    if action!="interpret":
        result=subprocess.run([ROOT/"target/release/e42.exe"],input=encode("\n".join(rows))+b"\n",
                              capture_output=True,timeout=5,check=True)
        y=result.stdout.decode().strip()
        require(y in ("true","false","unknown"),"worker_refusal")
        out.update(answer=y,status="executed")
    return out


def respond(q,doc,action):
    if action=="validate":
        g=strict(q)
        s=evidence(doc)
        return dict(solve(g,s,validate=True),digest=s["sha256"],goal=g)
    require(len(q)<=256,"input_budget")
    if q.lower().startswith("does the panel"):
        return panel(q,doc,action)
    if action=="interpret" and q.lower().startswith("convert "):
        v=quantity(q)
        del v["answer"]
        return dict(status="interpreted",goal=v)
    require(not re.search(r"\b(?:all|each|every|either)\b",q.lower()),"unsupported_scope")
    out=ask(q,doc,action)
    if out.get("goal") and type(out["goal"])==dict:
        out["spans"]=[[m.start(),m.end(),m.group()] for m in re.finditer(r"[a-zA-Z]+",q)]
    if out.get("status")=="ambiguous":
        out["ids"]=[o["id"] for o in doc["objects"]]
        out["scope"]="this observation only"
    return out


def main(args):
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["interpret","validate","execute","clarify","alternatives","explain"])
    p.add_argument("request")
    p.add_argument("--scene",type=Path)
    a=p.parse_args(args)
    try:
        if a.scene:
            with a.scene.open("rb") as f:
                doc=strict(f.read(65537))
        else:
            doc=None
        result=respond(a.request,doc,a.action)
    except (OSError,ValueError,RecursionError,subprocess.SubprocessError) as exc:
        result=dict(status="refused",reason=str(exc))
    print(json.dumps(result,indent=2))
    if result["status"]=="refused":
        raise SystemExit(1)
