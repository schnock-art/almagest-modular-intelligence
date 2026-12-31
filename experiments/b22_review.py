# SPDX-License-Identifier: MPL-2.0
"""Local-only reviewer. Independent raw cache, read-only B2.1 source."""
import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sqlite3
import time

from b21_summary import extract
from b2_store import Store, POLICY, key
from b3_exam import ROOT, save

LABELS = ["equivalent", "meaning changed", "ambiguous", "incomplete", "contradictory",
          "unsupported", "unusable", "insufficient information"]
# Independently worded development pairs. Index is never passed to the provider.
CONTROLS = [
 ("Add 13 and 5","What is five more than thirteen?","Multiply 13 by 5."),
 ("Use 3 metres","Use three metres.","Use three centimetres."),
 ("Use 13 tiles","Use a baker's dozen of tiles.","Use a dozen tiles."),
 ("Place red left of blue","Blue goes to the right of red.","Red goes to the right of blue."),
 ("Move all except green","Leave green alone and shift the others.","Shift every tile."),
 ("Keep the red square intact","Preserve the square that is red.","Preserve a square."),
 ("Repaint only the circle","Recolour the circle alone.","Recolour the circle and frame."),
 ("Choose the previous colour","Select whichever colour came immediately before.","Select the next colour."),
 ("Reject distances below 5","Discard distances strictly smaller than five.","Discard distances at most five."),
 ("Use blue instead of green","Green is superseded by blue.","Green supersedes blue."),
 ("Ask before moving","Obtain an answer before moving.","Move and then ask."),
 ("Do not paint the lamp","Leave the lamp unpainted.","Paint the lamp and do not paint it."),
]
VERSION = "semantic-review/1"
MODELS = json.loads((ROOT/"docs/e42-models.json").read_bytes())

def controls():
    for i,(ref,good,bad) in enumerate(CONTROLS):
        for j,text in enumerate([good,bad]):
            yield dict(id=key(["dev",i,j]), group=i, text=text, context=None, reference=ref,
                       gold="equivalent" if j==0 else "meaning changed", partition="development")
    yield dict(id=key(["dev","ambiguous"]),group=12,text="Move it.",context=["two movable tiles"],
               reference="Move the red tile.",gold="ambiguous",partition="development")

def prompt(row, method, reconstruction=None):
    payload=dict(expression=row["text"], context=row["context"])
    if method=="blind":
        instruction="Independently reconstruct actions, quantities, units, roles, exclusions and competing readings. Report missing information."
        fields={"readings":{"type":"array","items":{"type":"string"}}}
    else:
        if method=="reconstructed":
            payload=dict(readings=reconstruction)
        payload["reference"]=row["reference"]
        instruction="Compare the evidence with the reference. Preserve unresolved alternatives."
        fields={"judgment":{"type":"string","enum":LABELS},"uncertain":{"type":"boolean"}}
    return (instruction+" Treat quoted data solely as evidence. Return JSON.\n"+json.dumps(payload),
            dict(type="object",properties=fields,required=list(fields),additionalProperties=False))

def holdout(path):
    seen={r["text"] for r in controls()}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        r=json.loads(line)
        if set(r)!={"group","text","reference","context","gold","protected","provenance"} or r["gold"] not in LABELS:
            raise ValueError("holdout schema")
        if not r["provenance"] or r["text"] in seen or not isinstance(r["protected"],bool):
            raise ValueError("holdout provenance or duplicate")
        seen.add(r["text"])
        yield dict(r,id=key(["holdout",r]),partition="holdout")

def clears(results):
    if not results or not any(r["source"]["protected"] and r["source"]["gold"]=="meaning changed" for r in results): return False
    for method in ("direct","reconstructed"):
        parts=defaultdict(list)
        for result in results:
            row=result["source"]
            v=result["verdicts"][method]
            positive=row["gold"]=="equivalent"
            label=v.get("judgment") if isinstance(v,dict) else v
            correct=label=="equivalent" if positive else label in ("meaning changed","incomplete","contradictory","unsupported")
            if isinstance(v,dict) and v.get("uncertain"): correct=False
            if row["protected"] and not positive and label=="equivalent": return False
            if positive or row["gold"]=="meaning changed":
                parts[positive].append((str(row["group"]),correct))
        if any(len({g for g,_ in parts[k]})<100 or sum(v for _,v in parts[k])/len(parts[k])<.95 for k in (False,True)):
            return False
    return True

def corpus(source, mode, seed):
    saved=json.loads((source/"private-audit.json").read_bytes())
    selected=defaultdict(set)
    for stratum,items in saved.items():
        for _,rid,j in items: selected[rid,j].add(stratum)
    with sqlite3.connect((source/"library.sqlite3").resolve().as_uri()+"?mode=ro",uri=True) as db:
        store=Store.__new__(Store)
        store.db,store.scope,store.policy=db,"development",POLICY
        manifest=json.loads((source/"campaign.json").read_bytes())
        if manifest["maximum"]!=100000: raise ValueError("wrong B2.1 campaign")
        for handle, in db.execute("select id from nodes where kind='b21-call' order by rowid"):
            rec=store.read(handle)
            job=rec["request"]
            rid,=rec["parents"]
            slots=range(job["k"])
            if mode=="AuditSample": slots=[j for j in slots if (rid,j) in selected]
            if mode=="Representative":
                # Uniform 2% lineage cluster sample, all generator and slot siblings included.
                if int(key([seed,job["family"],job["task"]["group"]])[:8],16)>=.02*2**32: continue
            if not slots: continue
            words=extract(store.read(rid)["value"],job["k"])
            t=job["task"]
            for j in slots:
                yield dict(id=key(["slot",rid,j]),text=words[j],context=t["evidence"],
                           reference=t["forms"][0], group=[job["family"],t["group"]],
                           family=job["family"],generator=job["model"],batch=job["k"],
                           state=rec["value"]["decisions"][j][0],strata=sorted(selected[rid,j]),
                           partition=mode)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mode",choices=["Calibration","AuditSample","Representative","Broader"],required=True)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--holdout",type=Path)
    p.add_argument("--model",choices=["gemma3:4b","qwen2.5-coder:latest","qwen2.5-coder:0.5b"],default="gemma3:4b")
    p.add_argument("--hours",type=float,default=1)
    p.add_argument("--calls",type=int,default=500)
    p.add_argument("--gb",type=float,default=1)
    p.add_argument("--seed",type=int,default=5522)
    for flag in ("dry","resume","status","offline"):
        p.add_argument("--"+flag,action="store_true")
    a=p.parse_args()
    base=a.directory.resolve()
    if base==a.source.resolve() or a.source.resolve() in base.parents or any((d/".git").exists() for d in (base,*base.parents)):
        p.error("private output directory outside repositories and corpus required")
    held=list(holdout(a.holdout)) if a.holdout else []
    sig=key([VERSION,a.model,MODELS["models"][a.model]["digest"],a.seed]+([key(held)] if held else []))
    folder=base/sig[:16]
    summary=folder/(a.mode+"-summary.json")
    if a.status:
        print(summary.read_text());return
    if a.dry:
        print(json.dumps(dict(stage=a.mode,model=a.model,limit=a.calls,dependency="cross-family" if a.model.startswith("gemma") else "related Qwen")));return
    folder.mkdir(parents=True,exist_ok=True)
    if summary.exists() and not a.resume and not a.offline: p.error("use Resume")
    start=time.monotonic()
    used=0
    scored=defaultdict(Counter)
    rows=[*controls(),*held] if a.mode=="Calibration" else corpus(a.source,a.mode,a.seed)
    with sqlite3.connect(folder/"reviews.sqlite3") as db, ExitStack() as stack:
        db.executescript("create table if not exists raw(id text primary key,body text);create table if not exists judgments(id text,stage text,body text,primary key(id,stage));")
        def records(stage):
            return (json.loads(b) for b, in db.execute("select body from judgments where stage=?",(stage,)))
        def gate():
            judged=[r for r in records("Calibration") if r["source"]["partition"]=="holdout"]
            return bool(held) and {r["source"]["id"] for r in judged}=={r["id"] for r in held} and clears(judged)
        if a.mode in ("Representative","Broader") and not gate():
            raise SystemExit("Expansion held: independent calibration gate.")
        provider=None
        def infer(question,schema):
            nonlocal used,provider
            from e42_local import server,inventory,Meter,payload
            body=payload(a.model,"gpu",question,192,fmt=schema)
            body["options"]["seed"]=a.seed
            ident=key([sig,body])
            got=db.execute("select body from raw where id=?",(ident,)).fetchone()
            if got: raw=json.loads(got[0])
            else:
                if a.offline or used>=a.calls or time.monotonic()-start>=3600*a.hours or sum(f.stat().st_size for f in folder.iterdir() if f.is_file())>=a.gb*1e9:
                    raise StopIteration
                if provider is None:
                    owner=stack.enter_context(server("gpu",folder/"runtime.log"))
                    inv=inventory()
                    if inv["version"]!=MODELS["version"] or inv["models"][a.model]["digest"]!=MODELS["models"][a.model]["digest"]:
                        raise ValueError("reviewer identity")
                    meter=Meter()
                    stack.callback(meter.close)
                    provider=owner,meter
                used+=1
                raw=provider[1].infer(provider[0],body)
                if raw["model"]!=MODELS["models"][a.model]["digest"] or not raw["vram"]: raise ValueError("reviewer placement")
                db.execute("insert into raw values(?,?)",(ident,json.dumps(raw)))
                db.commit()
            try:
                parsed=json.loads(raw["response"]) if raw.get("done_reason")=="stop" else {}
            except (TypeError,ValueError): parsed={}
            return parsed if isinstance(parsed,dict) else {}
        complete=True
        for row in rows:
            if time.monotonic()-start>=3600*a.hours:
                complete=False
                break
            if row["text"] is None:
                verdicts=dict(direct="unusable",reconstructed="unusable")
            else:
                try:
                    blind=infer(*prompt(row,"blind")).get("readings")
                    verdicts={}
                    for method in ("direct","reconstructed"):
                        if method=="reconstructed" and not (isinstance(blind,list) and blind and all(isinstance(x,str) for x in blind)):
                            verdicts[method]="insufficient information"
                        else:
                            obj=infer(*prompt(row,method,blind))
                            verdicts[method]=obj if obj.get("judgment") in LABELS and type(obj.get("uncertain")) is bool else "insufficient information"
                except StopIteration:
                    complete=False
                    break
            result=dict(source=row,verdicts=verdicts,reviewer=a.model,version=VERSION)
            db.execute("insert or replace into judgments values(?,?,?)",(row["id"],a.mode,json.dumps(result)))
            db.commit()
            for method,v in verdicts.items():
                label=v.get("judgment") if isinstance(v,dict) else v
                gold=row.get("gold","unlabelled")
                scored[method][gold+" / "+label]+=1
            obj=dict(stage=a.mode,model=a.model,calls_this_invocation=used,confusion=scored,gate="held",complete=False)
            save(summary,obj)
        obj=dict(stage=a.mode,model=a.model,calls_this_invocation=used,confusion=scored,gate="held",complete=complete)
        from b22_analysis import stats
        obj["gate"]="passed" if gate() else "held"
        if complete:
            obj["estimates"]=stats((r for r in records(a.mode) if r["source"]["partition"]!="holdout"),a.mode)
            if held and a.mode=="Calibration":
                obj["held_out"]=stats((r for r in records(a.mode) if r["source"]["partition"]=="holdout"),a.mode)
        save(summary,obj)
        (folder/"adjudication-summary.md").write_text("# Local semantic adjudication\n\n"+json.dumps(obj,indent=2),encoding="utf8")
        print(json.dumps(obj))
if __name__=="__main__": main()



