"""Verify and summarize the completed test-only rehearsal checkpoints."""
import collections
import hashlib
import json
import pathlib
import statistics
import m313_rehearsal as rehearsal
import m311_verify_archive as archive

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/"target/m313-rehearsal-v2"
manifest=json.loads((OUT/"manifest.json").read_text(encoding="utf-8"))
original,_=archive.verify_archive()
artifacts={a["artifact"]:a for a in original["artifacts"]}
totals=collections.Counter();timings=collections.defaultdict(list);condition_rows=[];fingerprints=rehearsal.source_fingerprints()
if len(manifest["conditions"])!=16:raise RuntimeError("incomplete rehearsal")
for condition,info in sorted(manifest["conditions"].items()):
    path=ROOT/pathlib.PureWindowsPath(info["path"])
    blob=path.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=info["sha256"]:raise RuntimeError("checkpoint hash mismatch: "+condition)
    data=json.loads(blob)
    if not data["test_only"] or data["source_sha256"]!=fingerprints or data["models"]!=40 or data["groups_per_stratum"]!=16 or data["bootstrap_repetitions"]!=10000 or not data["slice_timings"]:raise RuntimeError("checkpoint configuration mismatch")
    for r in data["results"]:
        a=artifacts[r["artifact"]]
        if a["condition"]!=condition or a["sha256"]!=r["sha256"]:raise RuntimeError("artifact identity mismatch")
        if r["analysis"]["status"]!="ok":raise RuntimeError("incomplete model analysis")
        totals["model_records"]+=1;totals["paired" if not r["shuffled"] else "shuffled"]+=1
        totals["boundary_attempts"]+=r["analysis"]["boundary_attempts"]
        totals["boundary_float_disagreements"]+=len(r["analysis"]["boundary_float_truth_disagreements"])
        for name,s in r["analysis"]["slices"].items():
            totals["slices"]+=1
            for interval in s["paired_intervals"].values():totals["decision_interval_"+interval["status"]]+=1
            if name.startswith("quantization_"):
                x=s["paired_intervals"].get("protected_vs_normalization_correct",{})
                totals["grid_interval_"+x.get("status","missing")]+=1
            if name=="source_invalid":totals["universal_nonabstentions"]+=s["routes"]["protected"]["nonabstentions_on_universal"]
        if not r["shuffled"]:
            for route in ("raw","protected","normalization","known_inverse","constant","uncorrected"):
                timings[(r["family"],route)].append(r["timing"][route]["median_ns"])
            timings[(r["family"],"loading")].append(r["model_loading_ns"])
            timings[(r["family"],"preparation")].append(r["preparation_ns"])
    for group in data["gates"]:
        totals["overall_mapping_"+group["overall_mapping"]]+=1
        totals["overall_runtime_"+group["overall_runtime"]]+=1
    condition_rows.append({"condition":condition,"wall_seconds":data["wall_seconds"],"bytes":len(blob),"sha256":info["sha256"]})
    del data,blob
summary={"schema":"ami.m313.rehearsal-summary.v1","test_only":True,"full_driver_wall_seconds":manifest["wall_seconds_this_run"],"condition_count":len(condition_rows),"result_bytes":sum(r["bytes"] for r in condition_rows),"counts":dict(totals),"median_ns":{family+"__"+route:statistics.median(values) for (family,route),values in timings.items()},"conditions":condition_rows}
path=OUT/"summary.json"
with path.open("x",encoding="utf-8") as f:json.dump(summary,f,indent=2,allow_nan=False)
print(json.dumps(summary,indent=2))
