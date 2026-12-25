"""Checkpoint the complete sealed test rehearsal one condition at a time."""
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import m311_verify_archive as archive
import m313_rehearsal as rehearsal

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"target/m313-rehearsal-v2"
manifest,_=archive.verify_archive()
conditions=sorted({a["condition"] for a in manifest["artifacts"]})
OUT.mkdir(parents=True,exist_ok=True)
started=time.perf_counter()
manifest_path=OUT/"manifest.json"
previous=json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"conditions":{}}
for condition in conditions:
    destination=OUT/(condition+".json")
    if destination.exists():
        sidecar=OUT/(condition+".sha256")
        expected=previous["conditions"].get(condition,{}).get("sha256")
        if expected is None and sidecar.exists():expected=sidecar.read_text(encoding="ascii").strip()
        actual=hashlib.sha256(destination.read_bytes()).hexdigest()
        if expected is None or actual!=expected:raise RuntimeError("missing or invalid checkpoint digest "+str(destination))
        existing=json.loads(destination.read_text(encoding="utf-8"))
        if existing["conditions"]!=[condition] or existing["models"]!=40 or existing["bootstrap_repetitions"]!=10000 or existing["groups_per_stratum"]!=16 or not existing["slice_timings"] or existing.get("source_sha256")!=rehearsal.source_fingerprints():
            raise RuntimeError("refusing incompatible checkpoint "+str(destination))
        print("verified checkpoint",condition,flush=True)
        continue
    print("starting",condition,flush=True)
    temporary=OUT/(condition+f".{time.time_ns()}.partial")
    subprocess.run([sys.executable,str(ROOT/"experiments/m313_rehearsal.py"),"--condition",condition,"--all-models","--repetitions","10000","--slice-timings","--output",str(temporary)],cwd=ROOT,check=True)
    temporary.replace(destination)
    with (OUT/(condition+".sha256")).open("x",encoding="ascii") as sidecar:
        sidecar.write(hashlib.sha256(destination.read_bytes()).hexdigest()+"\n")
    print("checkpointed",condition,flush=True)
files={condition:{"path":str((OUT/(condition+".json")).relative_to(ROOT)),"sha256":hashlib.sha256((OUT/(condition+".json")).read_bytes()).hexdigest()} for condition in conditions}
if manifest_path.exists():
    if previous.get("conditions")!=files:raise RuntimeError("existing manifest does not match verified checkpoints")
else:
    with manifest_path.open("x",encoding="utf-8") as output:
        json.dump({"schema":"ami.m313.full-test-rehearsal.v1","conditions":files,"wall_seconds_this_run":time.perf_counter()-started},output,indent=2)
print("verified completed checkpoints" if previous.get("conditions") else "completed all conditions",len(conditions),"in",time.perf_counter()-started,"seconds",flush=True)
