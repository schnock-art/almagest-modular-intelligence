"""End-to-end rehearsal; only independent test-namespace scenes are allowed."""
import argparse
import hashlib
import json
import pathlib
import subprocess
import time

import m311_verify_archive as archive
import m312_generator as generator
import m313_pipeline as pipeline

ROOT=pathlib.Path(__file__).resolve().parents[1]
SOURCE_PATHS=("experiments/m313_rehearsal.py","experiments/m313_pipeline.py","experiments/m312_evaluate.py","experiments/m312_generator.py","experiments/m311_verify_archive.py","src/bin/m313-bench.rs","src/m3.rs","src/m301.rs","src/m31_model.rs","Cargo.lock","docs/m3.1.1-wraparound-protocol.md")
def source_fingerprints():
    result={path:hashlib.sha256((ROOT/path).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for path in SOURCE_PATHS}
    executable=ROOT/"target/release"/("m313-bench.exe" if __import__("os").name=="nt" else "m313-bench")
    result[str(executable.relative_to(ROOT))]=hashlib.sha256(executable.read_bytes()).hexdigest()
    return result

def run_model(groups, condition, item, *, repetitions, slice_timings=False):
    transform,radius,mode=condition.split("__")
    model=archive.load_bound_model(archive.DEFAULT_ARCHIVE,item)
    variants=[(g,v) for g in groups for v in g["variants"] if v["radius_mode"]==radius]
    scenes=[{"scene":v["scene"],"truth":v["label"],"stratum":g["stratum"]} for g,v in variants]
    request={"model_json":json.dumps(model,separators=(",",":")),"calibration":item["calibration_max_per_pointer_deg"],"min":item["training_norm_min"],"max":item["training_norm_max"],"mode":mode,"transform":transform,"radius":radius,"scenes":scenes}
    exe=ROOT/"target/release"/("m313-bench.exe" if __import__("os").name=="nt" else "m313-bench")
    def invoke(req):
        return json.loads(subprocess.run([str(exe)],input=json.dumps(req,separators=(",",":")),text=True,capture_output=True,check=True).stdout)
    bench=invoke(request)
    if len(bench["rows"])!=len(variants):raise RuntimeError("incomplete Rust output")
    rows=[]
    for rust,(group,v) in zip(bench["rows"],variants):
        if rust["group_id"]!=v["scene"]["group_id"] or rust["variant"]!=v["scene"]["variant"]:raise RuntimeError("observation ordering mismatch")
        rows.append({"group_id":group["group_id"],"stratum":group["stratum"],"variant":v["scene"]["variant"],"truth":v["label"],"exact_separation":group["exact_separation"],"resolution":v["scene"]["resolution_px"],"noise":v["scene"]["noise_bound_per_axis_px"],"grid":v["scene"]["quantization_px"],"calibration_deg":item["calibration_max_per_pointer_deg"],"rust":rust})
    per_slice={}
    if slice_timings:
        for name,predicate in pipeline.slice_predicates().items():
            if mode=="continuous" and name.startswith("quantization_"):continue
            ids=[i for i,r in enumerate(rows) if not groups[i//4]["panel"] and predicate(r)]
            if len(ids)<5 or len({rows[i]["group_id"] for i in ids})<5:continue
            subset=dict(request);subset["scenes"]=[scenes[i] for i in ids]
            timed=invoke(subset)
            per_slice[name]={k:v["median_ns"] for k,v in timed["timing"].items()}
    analysis=pipeline.analyze_model(rows,groups,mode=mode,repetitions=repetitions,slice_timings=per_slice)
    return {"condition":condition,"artifact":item["artifact"],"sha256":item["sha256"],"family":item["family"],"objective":item["objective"],"seed":item["seed"],"shuffled":item["shuffled"],"model_loading_ns":bench["model_loading_ns"],"preparation_ns":bench["preparation_ns"],"timing":bench["timing"],"analysis":analysis}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--condition",default="independent_rotations__fixed__quantized")
    parser.add_argument("--all-conditions",action="store_true")
    parser.add_argument("--all-models",action="store_true")
    parser.add_argument("--groups-per-stratum",type=int,default=16,choices=range(1,17))
    parser.add_argument("--repetitions",type=int,default=10000)
    parser.add_argument("--slice-timings",action="store_true")
    parser.add_argument("--output",type=pathlib.Path)
    args=parser.parse_args()
    start=time.perf_counter();fingerprints=source_fingerprints();manifest,_=archive.verify_archive()
    groups=[generator.generate_test_group(16*s+j) for s in range(32) for j in range(args.groups_per_stratum)]+[generator.generate_test_group(i) for i in range(512,544)]
    conditions=sorted({a["condition"] for a in manifest["artifacts"]}) if args.all_conditions else [args.condition]
    output=ROOT/"target/m313-rehearsal";output.mkdir(parents=True,exist_ok=True)
    results=[]
    for condition in conditions:
        items=[a for a in manifest["artifacts"] if a["condition"]==condition]
        if not args.all_models:
            selected=next(s for s in manifest["selected"] if s["condition"]==condition)
            items=[a for a in items if a["artifact"]==selected["artifact"]]
        for item in items:
            r=run_model(groups,condition,item,repetitions=args.repetitions,slice_timings=args.slice_timings)
            results.append(r)
            if len(results)%5==0:print(f"completed {len(results)} test model runs",flush=True)
        print(f"finished {condition}: {len(items)} models, {len(groups)} test groups",flush=True)
    gates=[]
    for condition in conditions:
      for family in ("linear","relu64x2"):
       for objective in ("direction","cartesian"):
        paired=[r["analysis"] for r in results if r["condition"]==condition and r["family"]==family and r["objective"]==objective and not r["shuffled"] and r["analysis"]["status"]=="ok"]
        shuffled=[r["analysis"] for r in results if r["condition"]==condition and r["family"]==family and r["objective"]==objective and r["shuffled"] and r["analysis"]["status"]=="ok"]
        names=list(paired[0]["slices"]) if paired else []
        slice_gates={}
        for name in names:
            mapping={"status":"not_applicable_identity"} if condition.startswith("identity__") else pipeline.mapping_gate(paired,shuffled,name)
            comparisons=[]
            if len(paired)==5 and len(shuffled)==5:
                for pi,p in enumerate(paired):
                    for si,s in enumerate(shuffled):
                        comparisons.append({"paired_seed_index":pi,"shuffled_seed_index":si,"raw_interval":pipeline.shuffled_feature_interval(p,s,name,groups,repetitions=args.repetitions,route="model"),"protected_interval":pipeline.shuffled_feature_interval(p,s,name,groups,repetitions=args.repetitions,route="protected")})
            slice_gates[name]={"mapping":mapping,"runtime":pipeline.runtime_gate(paired,name),"paired_vs_shuffled_feature_intervals":comparisons}
        def overall(kind):
            if kind=="mapping" and condition.startswith("identity__"):return "not_applicable_identity"
            states=[v[kind]["status"] for v in slice_gates.values() if v[kind]["status"] not in ("not_applicable_identity","not_applicable_source_invalid","quality_pass")]
            if not states or any(v=="inconclusive" for v in states):return "inconclusive"
            return "pass" if all(v=="pass" for v in states) else "fail"
        gates.append({"condition":condition,"family":family,"objective":objective,"slices":slice_gates,"overall_mapping":overall("mapping"),"overall_runtime":overall("runtime")})
    path=args.output or output/f"rehearsal-{time.time_ns()}.json"
    if source_fingerprints()!=fingerprints:raise RuntimeError("source or benchmark executable changed during rehearsal")
    with path.open("x",encoding="utf-8") as stream:
        json.dump({"schema":"ami.m313.test-rehearsal.v1","test_only":True,"source_sha256":fingerprints,"conditions":conditions,"models":len(results),"groups_per_stratum":args.groups_per_stratum,"bootstrap_repetitions":args.repetitions,"slice_timings":args.slice_timings,"wall_seconds":time.perf_counter()-start,"results":results,"gates":gates},stream,indent=2,allow_nan=False)
    print(f"wrote {path}: {len(results)} test model runs in {time.perf_counter()-start:.1f}s",flush=True)

if __name__=="__main__":main()
