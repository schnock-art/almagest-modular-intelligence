# SPDX-License-Identifier: MPL-2.0
"""Offline-first, separate checkpoint namespace for the expanded examination."""
import argparse
from collections import defaultdict,Counter
from contextlib import ExitStack
from html import escape
import hashlib
import json
from pathlib import Path
import sqlite3
import time

import b221
from b2_store import key
from b3_exam import ROOT,save
from b31_panels import benchmark,memory,external,SIZES

MODES=["Development","Selection","Calibration","Heldout","Representative","Audit","Benchmark","Memory","External","Inventory"]


def aggregate(db,mode):
    groups=defaultdict(list)
    for body, in db.execute("select body from results"):
        r=json.loads(body)
        groups[r["family"]].append(r)
    out={}
    for family,rows in groups.items():
        if mode=="Memory":
            for n in sorted({r["n"] for r in rows}):
                arms=[r["arms"] for r in rows if r["n"]==n]
                valid=all(x[p]["verified"] for x in arms for p in ("never","lru","fresh"))
                wall={p:sum(x[p]["wall"] for x in arms) for p in ("never","lru","fresh")}
                out[f"{family}/{n}"]=dict(blocks=len(arms),wall=wall,verified=valid,
                    setup=sum(x["setup"] for x in arms),
                    retention=1-wall["lru"]/wall["never"] if valid else None,
                    startup=1-wall["never"]/wall["fresh"] if valid else None)
        elif "label" in rows[0]:
            out[family]=b221.metrics(rows)
            if mode=="Audit":
                out[family]["strata"]={s:dict(Counter(r["label"] for r in rows if s in r["strata"]))
                    for s in sorted({s for r in rows for s in r["strata"]})}
        else:
            counts=Counter()
            for r in rows:
                counts["eligible"]+=1
                for k in ("A","B","H","issued","expected_refusal"):
                    if k in r: counts[k]+=int(r[k])
                if "B" in r and "A" in r: counts["recovered"]+=r["A"] and not r["B"]
            out[family]=dict(counts)
    return out


def report(folder,db,opts,complete):
    rows=aggregate(db,opts.mode)
    summary=dict(mode=opts.mode,profile=opts.profile,model=opts.model,complete=complete,results=rows)
    summary["records"]=db.execute("select count(*) from results").fetchone()[0]
    summary["inferences"]=db.execute("select count(*) from raw").fetchone()[0]
    from b31_scores import forecasts
    summary["forecasts"]=forecasts(db,folder,complete)
    raw=[json.loads(b) for b, in db.execute("select body from raw")]
    summary["inference_windows"]=dict(seconds=sum(r["ns"] for r in raw)/1e9,
        cpu_s=sum(r["cpu"] for r in raw),load_s=sum(r.get("load_duration") or 0 for r in raw)/1e9,
        peak_bytes=max((r["peak"] for r in raw),default=None),
        package_j=sum(r["pkg"] for r in raw) if raw and all(r["pkg"] for r in raw) else None,
        gpu_j=None)
    save(folder/"summary.json",summary)
    html="""<!doctype html><html lang=en><meta charset=utf-8><title>Nodian Examination Hall</title>
<style>body{margin:4vw;font:1rem system-ui;color:#153b37}td,th{padding:.6rem;text-align:left;border-bottom:1px solid #ccc}pre{white-space:pre-wrap}</style>
<h1>The Nodian Examination Hall · 3.1</h1>
<label>Filter families <input oninput="for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.innerText.toLowerCase().includes(this.value.toLowerCase())"></label>"""
    html+=f"<p>{opts.mode} · {opts.profile} · {summary['records']} records · complete {complete}</p>"
    html+="<details><summary>Forecasts · null means unavailable</summary><pre>"+escape(json.dumps(summary["forecasts"],indent=2))+"</pre></details>"
    html+="<pre>"+escape(json.dumps(summary["inference_windows"],indent=2))+"</pre>"
    html+="<table><thead><tr><th>Family<th>Measurements</thead><tbody>"
    for name,result in sorted(rows.items()):
        html+=f"<tr><td>{escape(name)}<td><pre>{escape(json.dumps(result,indent=2))}</pre></tr>"
    (folder/"hall.html").write_text(html+"</tbody></table>",encoding="utf8")
    print(folder,summary["records"],summary["inferences"],complete)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--mode",choices=MODES,required=True)
    p.add_argument("--profile",choices=SIZES,default="Smoke")
    p.add_argument("--model",choices=["gemma3:4b","qwen2.5-coder:latest","qwen2.5-coder:0.5b"],default="gemma3:4b")
    p.add_argument("--arms",default=",".join(b221.ARMS))
    p.add_argument("--department",choices=["all","scene","units","composition"],default="all")
    for k in ("directory","source","panel"): p.add_argument("--"+k,type=Path,required=k!="panel")
    for k,v in dict(calls=500,seconds=3600,mb=1000,checkpoint=50).items(): p.add_argument("--"+k,type=int,default=v)
    for k in ("offline","resume","status","dry"): p.add_argument("--"+k,action="store_true")
    a=p.parse_args()
    a.arms=a.arms.split(",")
    if not set(a.arms)<=set(b221.ARMS) or a.checkpoint<1: p.error("invalid arm or checkpoint")
    root=a.directory.resolve()
    if any((d/".git").exists() for d in (root,*root.parents)) or a.source.resolve() in (root,*root.parents):
        p.error("dedicated private directory required")
    identity=dict(version=1,mode=a.mode,profile=a.profile,model=a.model,arms=a.arms,department=a.department,
                  panel=key(a.panel.read_bytes().hex()) if a.panel else None)
    folder=root/(a.mode+"-"+a.profile+"-"+key(identity)[:10])
    if a.dry: print(folder,identity);return
    if a.status: print((folder/"progress.json").read_text());return
    if a.mode=="Inventory":
        from b3_inventory import inventory
        print(inventory());return
    manifest=json.loads((ROOT/"docs/b3-baseline.json").read_bytes())
    workers={"a3":"be364c8a105bc4cd27b9bf342bb92c7988997f5e64dda8536b28992cc834a2fc","m5":manifest["workers"]["m5"]}
    for name,digest in workers.items():
        if hashlib.sha256((ROOT/f"target/release/{name}.exe").read_bytes()).hexdigest()!=digest:
            raise ValueError("worker drift "+name)
    for path,digest in manifest["python"].items():
        if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=digest: raise ValueError("baseline drift")
    if a.mode in ("Selection","Calibration","Heldout","Representative") and not a.panel:
        p.error("independent panel required")
    if a.mode=="Representative":
        from b31_scores import qualified
        a.selected=qualified(root,identity)
        if not a.selected or a.model!="gemma3:4b":
            p.error("independent cross-family calibration required")
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/"exam.sqlite3"
    if path.exists() and not (a.resume or a.offline): p.error("use Resume")
    if a.offline and not path.exists(): p.error("missing records")
    with sqlite3.connect(path) as db,ExitStack() as stack:
        db.executescript("create table if not exists results(id text primary key,body text);create table if not exists raw(id text primary key,body text);")
        progress=folder/"progress.json"
        if a.offline:
            report(folder,db,a,json.loads(progress.read_bytes())["complete"])
            return
        save(folder/"manifest.json",identity)
        reviewer=b221.Reviewer(a,db,stack,folder)
        if a.mode=="Memory": jobs=memory(a.profile)
        elif a.mode=="Benchmark": jobs=benchmark(a.profile,a.department)
        elif a.mode=="External": jobs=external()
        else: jobs=b221.panel(a,reviewer)
        start=time.monotonic()
        done={r[0] for r in db.execute("select id from results")}
        def checkpoint(finished):
            save(progress,dict(records=len(done),calls_this_session=reviewer.calls,complete=finished))
        checkpoint(False)
        complete=True
        for ident,fn in jobs:
            if ident in done: continue
            if time.monotonic()-start>=a.seconds or path.stat().st_size>=a.mb*1e6:
                complete=False
                break
            t=time.perf_counter()
            try: row=fn()
            except InterruptedError:
                complete=False
                break
            row["seconds"]=time.perf_counter()-t
            db.execute("insert into results values(?,?)",(ident,json.dumps(row)))
            db.commit()
            done.add(ident)
            if len(done)%a.checkpoint==0: checkpoint(False)
        jobs.close()
        checkpoint(complete)
        report(folder,db,a,complete)


if __name__=="__main__": main()
