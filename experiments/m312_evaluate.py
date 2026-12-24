"""Test-only supplementary harness, using manifest-bound models and Rust endpoints."""
import json
import pathlib
import subprocess
import time

import m311_verify_archive as archive
import m312_generator as gen
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[1]

def selected_item(manifest, condition):
    selected=next(s for s in manifest["selected"] if s["condition"]==condition)
    return next(a for a in manifest["artifacts"] if a["artifact"]==selected["artifact"] and a["sha256"]==selected["sha256"])

def evaluate_test_group(group, condition, manifest, executable=None, artifact_path=None):
    if group["namespace"]!=gen.TEST_NAMESPACE: raise ValueError("only independent test namespace is enabled")
    transform,radius,mode=condition.split("__")
    item=selected_item(manifest,condition) if artifact_path is None else next(a for a in manifest["artifacts"] if a["artifact"]==artifact_path and a["condition"]==condition)
    model=archive.load_bound_model(archive.DEFAULT_ARCHIVE,item)
    executable=executable or ROOT/"target"/"release"/("m312-eval.exe" if __import__("os").name=="nt" else "m312-eval")
    requests=[]
    for variant in group["variants"]:
        if variant["radius_mode"]!=radius: continue
        requests.append({"scene":variant["scene"],"mode":mode,"transform":transform,"model":model,"calibration":item["calibration_max_per_pointer_deg"],"min":item["training_norm_min"],"max":item["training_norm_max"]})
    start=time.perf_counter_ns()
    process=subprocess.run([str(executable)],input="".join(json.dumps(r,separators=(",",":"))+"\n" for r in requests),text=True,capture_output=True,check=True)
    elapsed=time.perf_counter_ns()-start
    replies=[json.loads(line) for line in process.stdout.splitlines()]
    if len(replies)!=len(requests) or any("error" in r for r in replies): raise ValueError("Rust endpoint evaluation failed: "+process.stdout)
    selected=[v for v in group["variants"] if v["radius_mode"]==radius]
    return [{"group_id":group["group_id"],"stratum":group["stratum"],"variant":v["scene"]["variant"],"truth":v["label"],"artifact_sha256":item["sha256"],"calibration_deg":item["calibration_max_per_pointer_deg"],"exact_separation":group["exact_separation"],"rust":reply,"process_time_ns_all_variants":elapsed} for v,reply in zip(selected,replies)]

def summarize(rows, elapsed_ns=None):
    """Score exact truth and frozen Rust outputs; startup time is not inference timing."""
    summary={"attempts":len(rows),"labelled":0,"fallback":0,"source_invalid":0,"float_label_disagreements":0,"routes":{},"direction_error_deg":[],"calibration_exceedances":0,"hard_disagreements":0,"observation_collisions":0,"conflicting_collisions":0}
    for route in ("raw","protected","normalization","known_inverse","uncorrected"):
        summary["routes"][route]={"correct":0,"incorrect":0,"abstain":0,"below":0,"at_or_above":0}
    observations={}
    for row in rows:
        truth=row["truth"];r=row["rust"]
        summary["fallback"]+=int(r["fallback"]);summary["source_invalid"]+=int(r["target_direction"] is None)
        summary["labelled"]+=int(truth is not None)
        if truth is not None and r["float_label"] is not None and truth!=r["float_label"]:summary["float_label_disagreements"]+=1
        key=json.dumps(r["source"]["xy_px"],separators=(",",":"))
        observations.setdefault(key,[]).append(truth)
        for route,stats in summary["routes"].items():
            decision=r[route]
            if decision=="abstain": stats["abstain"]+=1
            else:
                stats[decision]+=1
                if truth is not None:stats["correct" if (decision=="below")==truth else "incorrect"]+=1
        target=r["target_direction"]; output=r["model_output"]
        if target is not None and output is not None:
            angles=[]
            for i in range(2):
                x,y=output[2*i:2*i+2];norm=float(np.hypot(x,y))
                if norm==0 or not np.isfinite(norm):break
                c,s=target[i];angles.append(float(np.degrees(np.arctan2(abs(y/norm*c-x/norm*s),x/norm*c+y/norm*s))))
            if len(angles)==2:
                summary["direction_error_deg"].append(angles)
                summary["calibration_exceedances"]+=int(any(angles[i]>row["calibration_deg"][i] for i in range(2)))
                def sep(v):
                    a,b=v
                    return float(np.degrees(np.arctan2(abs(a[1]*b[0]-a[0]*b[1]),a[0]*b[0]+a[1]*b[1])))
                raw_dirs=[[output[2*i]/np.hypot(output[2*i],output[2*i+1]),output[2*i+1]/np.hypot(output[2*i],output[2*i+1])] for i in range(2)]
                summary["hard_disagreements"]+=int((sep(raw_dirs)<10)!=(sep(target)<10))
    summary["observation_collisions"]=sum(len(v)-1 for v in observations.values() if len(v)>1)
    summary["conflicting_collisions"]=sum(1 for v in observations.values() if True in v and False in v)
    correct=summary["routes"]["protected"]["correct"]
    summary["ns_per_correct"]=None if elapsed_ns is None or correct==0 else elapsed_ns/correct
    return summary

def evaluate_all_test_models(group, condition, manifest):
    """Evaluate all frozen paired/shuffled seeds for one condition in test mode."""
    items=[a for a in manifest["artifacts"] if a["condition"]==condition]
    return [{"artifact":a["artifact"],"sha256":a["sha256"],"family":a["family"],"objective":a["objective"],"seed":a["seed"],"shuffled":a["shuffled"],"rows":evaluate_test_group(group,condition,manifest,artifact_path=a["artifact"])} for a in items]

def paired_bootstrap(groups, strata, *, repetitions=10000, seed=3112027, expected_groups_per_stratum=16):
    """Equal stratum/group weighted paired differences; group values may be None.

    Each value is a pair of per-group means or None for no eligible variants.
    Each stratum's original group list is resampled in full, including missing.
    """
    if repetitions<1 or not strata: raise ValueError("empty bootstrap")
    if any(len(members)!=expected_groups_per_stratum or len(set(members))!=len(members) or not any(groups[g] is not None for g in members) for members in strata.values()):
        return {"estimate":None,"interval":None,"undefined_replicates":repetitions}
    def estimate(sample):
        values=[]
        for members in sample:
            eligible=[groups[g][0]-groups[g][1] for g in members if groups[g] is not None]
            if not eligible:return None
            values.append(sum(eligible)/len(eligible))
        return sum(values)/len(values)
    ordered=[strata[k] for k in sorted(strata)]
    point=estimate(ordered);rng=np.random.Generator(np.random.PCG64(seed));samples=[];undefined=0
    for _ in range(repetitions):
        resampled=[[members[int(i)] for i in rng.integers(0,len(members),size=len(members))] for members in ordered]
        value=estimate(resampled)
        if value is None:undefined+=1
        else:samples.append(value)
    # Do not silently condition the interval on replicates with nonzero denominators.
    interval=None if undefined else np.quantile(samples,[0.025,0.975],method="linear").tolist()
    return {"estimate":point,"interval":interval,"undefined_replicates":undefined}

def main():
    import argparse
    parser=argparse.ArgumentParser(description="Exercise supplementary harness on independent test fixtures only")
    parser.add_argument("--test-group",type=int,required=True)
    parser.add_argument("--condition",default="identity__fixed__continuous")
    args=parser.parse_args()
    manifest,_=archive.verify_archive()
    print(json.dumps(evaluate_test_group(gen.generate_test_group(args.test_group),args.condition,manifest),allow_nan=False))

if __name__=="__main__": main()
