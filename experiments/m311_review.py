"""Development-only diagnostics of frozen artifacts. Never calls training."""
import hashlib
import json
import pathlib
from collections import Counter

import m31_train as t
import m311_verify_archive as verified
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "archives" / "m31-2026-12-25"
ORIGINAL = ARCHIVE / "target-m31"
manifest,records=verified.verify_archive(ARCHIVE)
doc = json.loads((ORIGINAL / "development-results.json").read_text(encoding="utf-8"))
items={item["artifact"]:item for item in manifest["artifacts"]}
results = []
lookup = {"below":1,"at_or_above":0,"abstain":-1}
for choice in doc["selected"]:
    r = records[choice["artifact"]]
    transform, radius, mode = r["condition"].split("__")
    rows = t.read_role("selection",radius,mode,transform)
    cal = t.read_role("calibration",radius,mode,transform)
    name = pathlib.PureWindowsPath(r["artifact"]).name
    payload = (ORIGINAL/name).read_bytes()
    if hashlib.sha256(payload).hexdigest() != r["sha256"]: raise RuntimeError("artifact hash mismatch")
    model = verified.load_bound_model(ARCHIVE,items[r["artifact"]])
    params = []
    for layer in model["layers"]:
        params += [np.array(layer["weights"]).reshape(layer["input"],layer["output"]), np.array(layer["bias"])]
    def data(rows):
        x,coords,target,valid,errors=t.arrays(rows)
        pred,good=t.directions(t.forward(params,x,r["family"]))
        teacher=target.reshape(-1,2,2)
        norm=np.hypot(coords.reshape(-1,2,2)[:,:,0],coords.reshape(-1,2,2)[:,:,1])
        source_angle=np.degrees(np.arcsin(np.clip(np.divide(errors,norm,out=np.zeros_like(errors),where=norm>0),0,1)))+1e-9
        residual=t.angles(pred,teacher)
        return x,coords,valid,good,pred,teacher,norm,source_angle,residual
    _,_,valid,good,pred,teacher,norm,source_angle,residual=data(rows)
    _,_,cv,cg,cp,ct,cn,ca,cr=data(cal)
    usable=cv&cg
    if not usable.any(): raise RuntimeError("empty calibration")
    truth=np.array([bool(row["label"]) for row in rows])
    labelled=np.array([row["label"] is not None for row in rows])
    source=np.array([lookup[row["source_decision"]] for row in rows])
    caldeg=np.asarray(r["calibration_max_per_pointer_deg"])
    trained_min=np.array(r["training_norm_min"]);trained_max=np.array(r["training_norm_max"])
    fallback=valid&(~good|((norm<trained_min)|(norm>trained_max)).any(axis=1))
    def classify(allowance):
        out,_=t.decisions(pred,source_angle+allowance,valid&good)
        out[fallback]=source[fallback]
        out[~valid]=-1
        return out
    official=classify(caldeg)
    counterfactual=classify(np.zeros(2))
    lost=labelled&(source>=0)&(official<0)
    gained=labelled&(source<0)&(official>=0)
    masks,_,_,_=t.masks(rows,valid)
    separation=np.degrees(np.arctan2(np.abs(teacher[:,0,1]*teacher[:,1,0]-teacher[:,0,0]*teacher[:,1,1]),np.sum(teacher[:,0]*teacher[:,1],axis=1)))
    masks.update({"observed_margin_le_0.1":labelled&(np.abs(separation-10)<=0.1),"observed_margin_0.1_to_1":labelled&(np.abs(separation-10)>0.1)&(np.abs(separation-10)<=1),"observed_margin_1_to_5":labelled&(np.abs(separation-10)>1)&(np.abs(separation-10)<=5),"observed_margin_gt_5":labelled&(np.abs(separation-10)>5),"source_uncertainty_le_1deg":labelled&(source_angle.sum(axis=1)<=1),"source_uncertainty_1_to_5deg":labelled&(source_angle.sum(axis=1)>1)&(source_angle.sum(axis=1)<=5),"source_uncertainty_gt_5deg":labelled&(source_angle.sum(axis=1)>5),"min_norm_lt_8":labelled&(norm.min(axis=1)<8),"min_norm_8_to_32":labelled&(norm.min(axis=1)>=8)&(norm.min(axis=1)<32),"min_norm_ge_32":labelled&(norm.min(axis=1)>=32)})
    def counts(mask):
        groups=len({rows[i]["group_id"] for i in np.flatnonzero(mask)})
        lab=mask&labelled
        return {"attempts":int(mask.sum()),"groups":groups,"eligible":int(mask.sum())>=5 and groups>=5,"baseline_correct":int(np.sum(lab&(source>=0)&(source==truth))),"baseline_incorrect":int(np.sum(lab&(source>=0)&(source!=truth))),"baseline_abstain":int(np.sum(lab&(source<0))),"candidate_correct":int(np.sum(lab&(official>=0)&(official==truth))),"candidate_incorrect":int(np.sum(lab&(official>=0)&(official!=truth))),"candidate_abstain":int(np.sum(lab&(official<0))),"additional_abstentions":int(np.sum(mask&lost)),"recovered_decisions":int(np.sum(mask&gained))}
    alternatives={}
    for q in (0.5,0.9,0.95,0.99,1.0):
        allowance=np.quantile(cr[usable],q,axis=0)+1e-9
        out=classify(allowance)
        alternatives[str(q)]={"per_pointer_allowance_deg":allowance.tolist(),"selection_exceed_any_pointer":int(np.sum(valid&good&(residual>allowance).any(axis=1))),"correct":int(np.sum(labelled&(out>=0)&(out==truth))),"incorrect":int(np.sum(labelled&(out>=0)&(out!=truth))),"abstain":int(np.sum(labelled&(out<0)))}
    joint=np.max(cr[usable],axis=1)
    def distance(features):
        a,b=features[:,0],features[:,1]
        return np.degrees(np.arctan2(np.abs(a[:,1]*b[:,0]-a[:,0]*b[:,1]),np.sum(a*b,axis=1)))
    joint_residual=np.abs(distance(cp)-distance(ct))
    joint_alternatives={}
    for q in (0.9,0.95,0.99,1.0):
        allowance=float(np.quantile(joint_residual[usable],q)+1e-9)
        out=classify(np.array([allowance,0.0]))
        joint_alternatives[str(q)]={"joint_separation_allowance_deg":allowance,"correct":int(np.sum(labelled&(out>=0)&(out==truth))),"incorrect":int(np.sum(labelled&(out>=0)&(out!=truth))),"abstain":int(np.sum(labelled&(out<0))),"selection_joint_exceed":int(np.sum(valid&good&(np.abs(distance(pred)-distance(teacher))>allowance)))}
    norm_residual={}
    for name,mask in (("lt_8",norm.min(axis=1)<8),("8_to_32",(norm.min(axis=1)>=8)&(norm.min(axis=1)<32)),("ge_32",norm.min(axis=1)>=32)):
        m=mask&valid&good
        norm_residual[name]={"count":int(m.sum()),"pointer_mean_deg":residual[m].mean(axis=0).tolist() if m.any() else None,"pointer_max_deg":residual[m].max(axis=0).tolist() if m.any() else None}
    results.append({"condition":r["condition"],"family":r["family"],"objective":r["objective"],"seed":r["seed"],"artifact_sha256":r["sha256"],"calibration_count":int(usable.sum()),"calibration_per_pointer_residual_quantiles_deg":{str(q):np.quantile(cr[usable],q,axis=0).tolist() for q in (0.5,0.9,0.95,0.99,1.0)},"calibration_joint_max_residual_quantiles_deg":{str(q):float(np.quantile(joint,q)) for q in (0.5,0.9,0.95,0.99,1.0)},"selection_residual_by_source_norm":norm_residual,"exploratory_joint_separation_quantiles":joint_alternatives,"official_allowance_deg":caldeg.tolist(),"lost_baseline_decisions":int(lost.sum()),"gained_decisions":int(gained.sum()),"lost_with_no_model_allowance":int(np.sum(lost&(counterfactual<0))),"lost_when_allowance_added":int(np.sum(lost&(counterfactual>=0))),"invalid_source":int((~valid).sum()),"invalid_model_given_valid_source":int((valid&~good).sum()),"fallback":int(fallback.sum()),"slices":{name:counts(mask) for name,mask in masks.items()},"exploratory_per_pointer_quantiles":alternatives})
    if int(np.sum(labelled&(official>=0)&(official==truth))) != r["selection"]["protected_correct"]:raise RuntimeError("candidate result mismatch")
    if int(np.sum(labelled&(official<0))) != r["selection"]["protected_abstain"]:raise RuntimeError("candidate abstention mismatch")

linear={}
for a in manifest["artifacts"]:
    if a["family"]=="linear" and not a["shuffled"]:
        linear.setdefault((a["condition"],a["objective"]),[]).append(a["sha256"])
independence=Counter(len(set(v)) for v in linear.values())
out={"schema":"ami.m311.diagnostics.v1","role":"selection plus calibration only","exploratory":True,"linear_unique_hashes_per_five_seeds":dict(independence),"results":results}
output=ROOT/"target"/"m311-diagnostics-reproduction.json"
output.parent.mkdir(parents=True,exist_ok=True)
output.write_text(json.dumps(out,indent=2,allow_nan=False),encoding="utf-8")
totals=Counter()
for r in results:
    s=r["slices"]["all_labelled"]
    for k in ("baseline_correct","baseline_incorrect","baseline_abstain","candidate_correct","candidate_incorrect","candidate_abstain","additional_abstentions","recovered_decisions"):totals[k]+=s[k]
print(json.dumps(dict(totals),sort_keys=True))
print("linear unique hash counts",dict(independence))
