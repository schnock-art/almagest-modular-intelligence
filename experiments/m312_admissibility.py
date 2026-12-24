"""Development-only frozen-model reachability report; no fitting or calibration."""
import csv
import json
import pathlib
import subprocess

import m31_train as t
import m311_verify_archive as archive
import numpy as np

ROOT=pathlib.Path(__file__).resolve().parents[1]
manifest,_=archive.verify_archive()
items={a["artifact"]:a for a in manifest["artifacts"]}
result=[]
mapping={"below":1,"at_or_above":0,"abstain":-1}
for selected in manifest["selected"]:
    item=items[selected["artifact"]]
    model=archive.load_bound_model(archive.DEFAULT_ARCHIVE,item)
    params=[]
    for layer in model["layers"]:
        params.extend([np.asarray(layer["weights"]).reshape(layer["input"],layer["output"]),np.asarray(layer["bias"])])
    transform,radius,mode=item["condition"].split("__")
    rows=t.read_role("selection",radius,mode,transform)
    x,coords,_,valid,error=t.arrays(rows)
    predicted,good=t.directions(t.forward(params,x,item["family"]))
    norm=np.hypot(coords.reshape(-1,2,2)[:,:,0],coords.reshape(-1,2,2)[:,:,1])
    source_err=np.degrees(np.arcsin(np.clip(np.divide(error,norm,out=np.zeros_like(error),where=norm>0),0,1)))+1e-9
    allowance=np.array(item["calibration_max_per_pointer_deg"])
    raw,_=t.decisions(predicted,source_err+allowance,valid&good)
    fallback=valid&(~good|((norm<np.array(item["training_norm_min"]))|(norm>np.array(item["training_norm_max"]))).any(axis=1))
    protected=raw.copy();source=np.array([mapping[r["source_decision"]] for r in rows]);protected[fallback]=source[fallback];protected[~valid]=-1
    label=np.array([r["label"] is not None for r in rows]);truth=np.array([bool(r["label"]) for r in rows])
    result_row={"condition":item["condition"],"family":item["family"],"objective":item["objective"],"seed":item["seed"],"calibration_sum_deg":float(allowance.sum()),"receiver_permits_below_at_min_uncertainty":bool(allowance.sum()<10),"receiver_permits_at_or_above_at_min_uncertainty":bool(allowance.sum()<170),"invalid_source_attempts":int((~valid).sum()),"invalid_model_given_valid_source":int((valid&~good).sum()),"fallback_attempts":int(fallback.sum())}
    for name,mask in (("positive",label&truth),("negative",label&~truth)):
        result_row[name+"_labelled"]=int(mask.sum())
        for route,values in (("raw",raw),("protected",protected)):
            for decision,n in ((1,"below"),(0,"at_or_above"),(-1,"abstain")):
                result_row[f"{name}_{route}_{n}"]=int(np.sum(mask&(values==decision)))
        result_row[name+"_fallback"]=int(np.sum(mask&fallback))
    request={"model":model,"calibration":item["calibration_max_per_pointer_deg"],"min":item["training_norm_min"],"max":item["training_norm_max"],"radius":radius,"mode":mode,"transform":transform}
    exe=ROOT/"target/release"/("m312-selection.exe" if __import__("os").name=="nt" else "m312-selection")
    actual=json.loads(subprocess.run([str(exe)],input=json.dumps(request),text=True,capture_output=True,check=True).stdout)
    for name in ("positive","negative"):
        expected=[result_row[name+"_labelled"]]+[result_row[f"{name}_{route}_{decision}"] for route in ("raw","protected") for decision in ("below","at_or_above","abstain")]+[result_row[name+"_fallback"]]
        if actual[name]!=expected:raise RuntimeError(f"Rust/Python class recount disagreement: {item['condition']} {name}")
    if actual["invalid_source"]!=result_row["invalid_source_attempts"]:raise RuntimeError("Rust/Python validity disagreement")
    result_row["rust_recount_match"]=True
    result.append(result_row)
fields=list(result[0])
with (ROOT/"docs/m3.1.2-admissibility.csv").open("w",encoding="utf-8",newline="") as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(result)
print(json.dumps([x for x in result if x["condition"].startswith("nonlinear_shear__variable")],indent=2))
