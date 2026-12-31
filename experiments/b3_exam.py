# SPDX-License-Identifier: MPL-2.0
"""Versioned fixed-panel examination, independent of the reference solver."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sqlite3
import statistics
import subprocess
import tempfile
import time
from collections import Counter, defaultdict

ROOT = Path(__file__).resolve().parents[1]
BASE = "AMI-Baseline-01"
REV = "c0eb5e6c2501d2906711c7af94b36126e0ca551d"
SIZES = dict(Smoke=256, Standard=6144, Comprehensive=32768)
DEPTS = "mathematics logic spatial perception language revision abstraction imagination investigation memory cooperation construction authority integration economics".split()


def save(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding="utf8")
    tmp.replace(path)


def h(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def spatial(i, seed):
    rng = random.Random(f"b3/1/{seed}/{i}")
    color = rng.choice(["red", "blue", "green"])
    rel = rng.choice(["left", "right"])
    objs = [dict(id="anchor", shape="sphere", x=0, y=0, color="yellow")]
    for j in range(8):
        objs.append(dict(id=str(j), shape="cube", x=rng.randint(-12, 12), y=j,
                         color=rng.choice(["red", "blue", "green"])))
    count = sum(o["color"] == color and (o["x"] * (1 if rel == "right" else -1) > 0) for o in objs)
    doc = dict(schema="ami.scene.v1", observation=f"b3-{i}", frame="table", objects=objs)
    goal = dict(schema="ami.goal.v1", op="count", result="integer", target=dict(color=color),
                relation=rel, reference=dict(shape="sphere"))
    stem = ["How many", "Count the", "Give the tally of"][i % 3]
    return doc, goal, f"{stem} {color} objects {rel} of the sphere?", str(count)


def measure(fn):
    start = time.perf_counter()
    try:
        result = fn()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        result = dict(ok=False, committed=False, error=type(exc).__name__)
    return dict(result, seconds=time.perf_counter() - start)


def scene_rows(i, seed):
    import language
    doc, goal, wording, expected = spatial(i, seed)

    def run(route):
        if route == "A":
            out = language.solve(goal, language.evidence(doc))
        else:
            out = language.ask(wording, doc)
        commit = out.get("status") == "executed"
        faithful = route == "A" or out.get("goal") == goal
        match = out.get("answer") == expected
        return dict(ok=commit and match and faithful, committed=commit, faithful=faithful,
                    answer_match=match, error=None if commit and match and faithful else out.get("reason", "semantic_or_execution"))
    return {r: measure(lambda: run(r)) for r in (["A", "B"] if i % 4 == 1 else ["B", "A"])}


def angle(i, seed, exe, tmp):
    rng = random.Random(f"angle/1/{seed}/{i}")
    a, b = [rng.randrange(360000) / 1000 for _ in range(2)]
    req = json.loads((ROOT / "fixtures/direct.json").read_bytes())
    req["inputs"]["a"]["value"] = a
    req["inputs"]["b"]["value"] = b
    tmp.write_text(json.dumps(req), encoding="utf8")
    d = math.radians(a-b)
    expected = math.degrees(math.atan2(abs(math.sin(d)), math.cos(d)))
    def run():
        raw = subprocess.run([str(exe), "run", str(tmp)], capture_output=True, timeout=20)
        result = json.loads(raw.stdout).get("result", {}) if not raw.returncode else {}
        ok = result.get("unit") == "deg" and abs(result.get("value", -999)-expected) < 1e-10
        return dict(ok=ok, committed=bool(result), error=None if ok else "execution")
    return {"A": measure(run)}


def report(db, folder, config):
    groups = defaultdict(list)
    errors = Counter()
    pairs = []
    for i, body in db.execute("select id,body from cases order by id"):
        rows = json.loads(body)
        for r, row in rows.items():
            groups[("spatial" if i%2 else "mathematics", r)].append(row)
            if row["error"]:
                errors[row["error"]] += 1
        if i%2:
            pairs.append((rows["A"]["ok"], rows["B"]["ok"]))
    table = []
    for (family, route), rows in groups.items():
        n = len(rows)
        commits = sum(x["committed"] for x in rows)
        ok = sum(x["ok"] for x in rows)
        table.append(dict(family=family, route=route, eligible=n, verified=ok, committed=commits,
                          incorrect_acceptance=commits-ok, selective_risk=(commits-ok)/commits if commits else None,
                          seconds=sum(x["seconds"] for x in rows)))
    def emit_csv(name, fields, rows):
        with (folder/name).open("w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(rows)
    if table:
        emit_csv("capability-matrix.csv", list(table[0]), table)
    emit_csv("bottlenecks.csv", ["first_observed","count"], [dict(first_observed=k,count=v) for k,v in errors.items()])
    forecasts = {f"F{i:02}":None for i in range(1,13)}
    mathrow = next((r for r in table if r["family"]=="mathematics"), None)
    if mathrow:
        forecasts["F06"] = [mathrow["verified"], mathrow["eligible"]]
    if pairs:
        forecasts["F07"] = [sum(a-b for a,b in pairs), len(pairs)]
    obj = dict(config=config, cases=db.execute("select count(*) from cases").fetchone()[0], rows=table,
               forecasts=forecasts, recovery_supplied_scene=sum(a and not b for a,b in pairs),
               departments={k:"partially supported" if k in ("mathematics","spatial","language","economics") else "unavailable in panel" for k in DEPTS})
    save(folder/"benchmark-results.json",obj)
    save(folder/"resource-accounting.json", dict(route_wall_seconds=table, package_joules=None,
         gpu_joules=None, peak_memory=None, process_tree_cpu=None, cache="fresh executions only"))
    (folder/"benchmark-summary.md").write_text(f"# {config['snapshot']} / {config['profile']}\n\n{obj['cases']} completed of {SIZES[config['profile']]} fixed cases.\n\n" +
        "\n".join(f"* {r['family']} {r['route']} verified {r['verified']} / {r['eligible']}" for r in table), encoding="utf8")
    from b3_hall import render
    render(folder)
    return obj


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--profile", choices=SIZES, default="Smoke")
    p.add_argument("--snapshot", default=BASE)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--seed",type=int,default=5523)
    p.add_argument("--hours",type=float,default=8)
    for flag in ("resume","dry","status","analyze"):
        p.add_argument("--"+flag, action="store_true")
    a=p.parse_args()
    if not a.snapshot.replace("-","").isalnum():
        p.error("snapshot identifier")
    folder=a.directory/a.snapshot/a.profile
    if a.status:
        print((folder/"progress.json").read_text())
        return
    if a.dry:
        print(json.dumps(dict(profile=a.profile, cases=SIZES[a.profile], calls=0)))
        return
    exe=ROOT/"target/release/ami.exe"
    config=dict(snapshot=a.snapshot,profile=a.profile,seed=a.seed,panel=1,evaluator=h(Path(__file__).read_text(encoding="utf-8-sig")),
                binary=hashlib.sha256(exe.read_bytes()).hexdigest())
    config["solver_sources"]={name:hashlib.sha256((ROOT/"experiments"/name).read_bytes()).hexdigest() for name in ("language.py","b1.py","a3_external.py")}
    if a.snapshot==BASE:
        manifest=json.loads((ROOT/"docs/b3-baseline.json").read_bytes())
        if manifest["release_sha256"] != config["binary"]:
            raise ValueError("baseline executable digest")
        for path, expected in manifest["python"].items():
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=expected:
                raise ValueError("baseline Python source "+path)
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/"cases.sqlite3"
    if path.exists() and not (a.resume or a.analyze):
        p.error("existing panel requires Resume")
    if a.analyze and not path.exists():
        p.error("missing panel")
    with sqlite3.connect(path) as db:
        db.executescript("create table if not exists cases(id integer primary key, body text);create table if not exists identity(config text primary key);")
        identities=db.execute("select config from identity").fetchall()
        if identities and json.loads(identities[0][0])!=config:
            raise ValueError("incompatible run")
        db.execute("insert or ignore into identity values(?)",(json.dumps(config),))
        db.commit()
        done={i for i, in db.execute("select id from cases")}
        end=time.monotonic()+3600*a.hours
        if not a.analyze:
            with tempfile.TemporaryDirectory(dir=folder) as td:
                for i in range(SIZES[a.profile]):
                    if i in done: continue
                    if time.monotonic()>=end: break
                    rows=scene_rows(i,a.seed) if i%2 else angle(i,a.seed,exe,Path(td)/"req.json")
                    db.execute("insert into cases values(?,?)",(i,json.dumps(rows)))
                    db.commit()
                    if i%128==0: save(folder/"progress.json",dict(completed=i+1,total=SIZES[a.profile]))
        save(folder/"progress.json",dict(completed=db.execute("select count(*) from cases").fetchone()[0],total=SIZES[a.profile]))
        print(json.dumps(report(db,folder,config)["rows"]))


if __name__=="__main__":
    main()

