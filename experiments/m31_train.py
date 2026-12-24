"""M3.1 development-only training. Run from repository root with NumPy 2.3.5.

Only m31-export roles train/early/tuning/calibration/selection are requested.
Artifacts and results are written under target/m31, outside version control.
"""
import os
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"

import hashlib
import json
import math
import pathlib
import subprocess
import sys
import time
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
TARGET = ROOT / "target" / "m31"
BIN = ROOT / "target" / "release" / ("ami.exe" if os.name == "nt" else "ami")
INFER = ROOT / "target" / "release" / ("m31-infer.exe" if os.name == "nt" else "m31-infer")
PROTOCOL = "cda72db62a371ce8682b7a21659d5ed290ce1054"
SEEDS = [11, 23, 37, 53, 71]
TRANSFORMS = ["identity", "independent_rotations", "linear_mix", "nonlinear_shear"]
ROLES = ["train", "early", "tuning", "calibration", "selection"]
RIDGES = [0.0, 1e-6, 1e-3, 1.0]
RNG_SPEC = "numpy.PCG64; float64; OpenBLAS threads=1"

def read_role(role, radius, input_mode, transform):
    command = [str(BIN), "m31-export", role, radius, input_mode, transform]
    result = subprocess.run(command, check=True, capture_output=True, text=True, encoding="utf-8")
    doc = json.loads(result.stdout)
    if doc["protocol_commit"] != PROTOCOL or doc["role"] != ("early_stopping" if role == "early" else role):
        raise RuntimeError("wrong protocol or role")
    rows = doc["rows"]
    for row in rows:
        group = row["group_id"]
        residue, sub = group % 10, (group // 10) % 5
        ok = residue < 6 if role == "train" else residue in (6, 7) and sub == {"early":0,"tuning":1,"calibration":2,"selection":3}[role]
        if not ok:
            raise RuntimeError("restricted exporter returned a prohibited group")
    return rows

def arrays(rows):
    x = np.asarray([r["candidate"] for r in rows], dtype=np.float64)
    coords = np.asarray([r["source"] for r in rows], dtype=np.float64).reshape(-1, 4)
    valid = np.asarray([r["source_valid"] for r in rows], dtype=bool)
    direction = np.asarray([r["target_direction"] if r["target_direction"] is not None else [[0., 0.], [0., 0.]] for r in rows], dtype=np.float64).reshape(-1, 4)
    errors = np.asarray([r["source_error"] for r in rows], dtype=np.float64)
    return x, coords, direction, valid, errors

def shuffled_targets(rows, target, valid, seed):
    groups = sorted({r["group_id"] for r in rows})
    permutation = np.random.default_rng(seed).permutation(groups).tolist()
    partner = {g: permutation[(i + 1) % len(permutation)] for i, g in enumerate(permutation)}
    lookup = {(r["group_id"], r["variant"]): i for i, r in enumerate(rows)}
    result = np.zeros_like(target)
    mask = valid.copy()
    for i, row in enumerate(rows):
        j = lookup[(partner[row["group_id"]], row["variant"])]
        mask[i] = bool(mask[i] and valid[j])
        result[i] = target[j]
    return result, mask

def ridge_fit(x, y, ridge):
    x_aug = np.column_stack((x, np.ones(len(x))))
    if ridge:
        penalty = np.zeros((4, 5), dtype=np.float64)
        penalty[:, :4] = np.eye(4) * math.sqrt(ridge)
        x_aug = np.vstack((x_aug, penalty))
        y = np.vstack((y, np.zeros((4, 4))))
    coefficient, _, rank, _ = np.linalg.lstsq(x_aug, y, rcond=None)
    return [coefficient[:4, :], coefficient[4, :]], int(rank)

def forward(params, x, family):
    if family == "linear":
        return x @ params[0] + params[1]
    return np.maximum(np.maximum(x @ params[0] + params[1], 0) @ params[2] + params[3], 0) @ params[4] + params[5]

def neural_fit(x, y, early_x, early_y, seed):
    rng = np.random.default_rng(seed)
    dims = [(4,64),(64,64),(64,4)]
    params = []
    for i,o in dims:
        scale = math.sqrt(6.0/(i+o))
        params.extend([rng.uniform(-scale,scale,(i,o)),np.zeros(o,dtype=np.float64)])
    first=[np.zeros_like(p) for p in params]; second=[np.zeros_like(p) for p in params]
    best_loss=float("inf"); best=None; best_epoch=0; stale=0; steps=0; history=[]
    for epoch in range(1,101):
        permutation=rng.permutation(len(x))
        for start in range(0,len(x),128):
            indexes=permutation[start:start+128]
            xx=x[indexes]; yy=y[indexes]
            h1=np.maximum(xx@params[0]+params[1],0); h2=np.maximum(h1@params[2]+params[3],0)
            pred=h2@params[4]+params[5]; delta=(pred-yy)*(2.0/pred.size)
            g4=h2.T@delta; g5=delta.sum(axis=0)
            delta2=(delta@params[4].T)*(h2>0); g2=h1.T@delta2; g3=delta2.sum(axis=0)
            delta1=(delta2@params[2].T)*(h1>0); gradients=[xx.T@delta1,delta1.sum(axis=0),g2,g3,g4,g5]
            steps+=1
            for i,g in enumerate(gradients):
                first[i]=0.9*first[i]+0.1*g; second[i]=0.999*second[i]+0.001*g*g
                params[i]-=0.001*(first[i]/(1-0.9**steps))/(np.sqrt(second[i]/(1-0.999**steps))+1e-8)
            if steps>=50000: break
        loss=float(np.mean((forward(params,early_x,"relu64x2")-early_y)**2));history.append(loss)
        if not math.isfinite(loss): raise FloatingPointError("nonfinite early-stopping loss")
        if loss<best_loss:
            best_loss=loss;best=[p.copy() for p in params];best_epoch=epoch;stale=0
        else: stale+=1
        if stale>=10 or steps>=50000: break
    return best,{"epochs":epoch,"updates":steps,"best_epoch":best_epoch,"best_early_mse":best_loss,"early_mse_by_epoch":history}

def artifact(params, family, objective):
    layers=[]
    for w,b in zip(params[::2],params[1::2]):
        layers.append({"input":int(w.shape[0]),"output":int(w.shape[1]),"weights":w.ravel(order="C").tolist(),"bias":b.tolist()})
    return {"schema":"ami.m31.adapter.v1","protocol_commit":PROTOCOL,"family":family,"objective":objective,"layers":layers}

def verify_frozen_inputs():
    for path in ["src/m3.rs","src/m2.rs","src/m21.rs","src/m301.rs","Cargo.lock","docs/m3.1-protocol.md"]:
        frozen=subprocess.run(["git","show",PROTOCOL+":"+path],cwd=ROOT,check=True,capture_output=True).stdout
        working=(ROOT/path).read_bytes().replace(b"\r\n",b"\n")
        if working != frozen:
            raise RuntimeError(f"frozen file differs from protocol commit: {path}")

def directions(raw):
    pair=raw.reshape(-1,2,2)
    norm=np.hypot(pair[:,:,0],pair[:,:,1])
    good=np.isfinite(pair).all(axis=(1,2)) & np.isfinite(norm).all(axis=1) & (norm>0).all(axis=1)
    out=np.zeros_like(pair)
    out[good]=pair[good]/norm[good,:,None]
    return out,good

def angles(pred, teacher):
    cross=np.abs(pred[:,:,1]*teacher[:,:,0]-pred[:,:,0]*teacher[:,:,1])
    dot=np.sum(pred*teacher,axis=2)
    return np.degrees(np.arctan2(cross,dot))

def decisions(features, angular_error, eligible):
    a,b=features[:,0,:],features[:,1,:]
    distance=np.degrees(np.arctan2(np.abs(a[:,1]*b[:,0]-a[:,0]*b[:,1]),np.sum(a*b,axis=1)))
    uncertainty=angular_error.sum(axis=1)+1e-9
    result=np.full(len(features),-1,dtype=np.int8)
    result[eligible & (distance+uncertainty<10.)]=1
    result[eligible & (distance-uncertainty>=10.)]=0
    return result,distance

def calibration(params,family,data):
    x,coords,teacher,valid,errors=arrays(data)
    pred,good=directions(forward(params,x,family));mask=valid&good
    if not mask.any(): raise RuntimeError("no valid calibration outputs")
    residual=angles(pred[mask],teacher.reshape(-1,2,2)[mask])
    return (residual.max(axis=0)+1e-9).tolist(),int(mask.sum())

def masks(rows, source_valid):
    labels=np.asarray([r["label"] is not None for r in rows],dtype=bool)
    truth=np.asarray([bool(r["label"]) for r in rows],dtype=bool)
    angle=np.asarray([r["angle_rad"] for r in rows],dtype=np.float64)
    delta=np.abs(angle[:,0]-angle[:,1]);separation=np.degrees(np.minimum(delta,2*np.pi-delta))
    wrap=(np.minimum(angle[:,0],angle[:,1])<np.radians(10)) & (np.maximum(angle[:,0],angle[:,1])>=np.radians(350))
    res=np.asarray([r["resolution_px"] for r in rows]); noise=np.asarray([r["noise_bound_per_axis_px"] for r in rows]);q=np.asarray([r["quantization_px"] for r in rows])
    result={"all_labelled":labels,"positive":labels&truth,"negative":labels&~truth,"near":labels&(np.abs(separation-10)<=0.1),"away":labels&(np.abs(separation-10)>0.1),"wraparound":labels&wrap,"source_valid":labels&source_valid,"source_invalid":~source_valid,"resolution_128":labels&(res==128),"resolution_256":labels&(res==256),"noisy":labels&(noise>0),"noise_free":labels&(noise==0)}
    return result,labels,truth,q

def evaluate(rows, params, family, objective, cal_deg, train_min, train_max, input_mode):
    x,coords,teacher,valid,errors=arrays(rows);teacher=teacher.reshape(-1,2,2)
    raw=forward(params,x,family);pred,good=directions(raw);teacher_valid=valid&good
    source=coords.reshape(-1,2,2);norm=np.hypot(source[:,:,0],source[:,:,1]);
    angular=np.zeros_like(errors);np.divide(errors,norm,out=angular,where=norm>0);angular=np.degrees(np.arcsin(np.clip(angular,0,1)))+1e-9
    decision_map={"below":1,"at_or_above":0,"abstain":-1}
    teacher_decision=np.asarray([decision_map[r["source_decision"]] for r in rows],dtype=np.int8)
    inverse_decision=np.asarray([decision_map[r["inverse_decision"]] for r in rows],dtype=np.int8)
    controls={name:np.asarray([decision_map[r[field]] for r in rows],dtype=np.int8) for name,field in (("source_normalization","source_decision"),("known_inverse","inverse_decision"),("uncorrected_or_identity_passthrough","uncorrected_decision"),("indexed_inverse","indexed_decision"),("atan2","atan2_decision"),("constant","constant_decision"))}
    raw_decision,_=decisions(pred,angular+cal_deg,teacher_valid)
    out_of_range=(norm<train_min).any(axis=1)|(norm>train_max).any(axis=1)
    fallback=valid & (~good | out_of_range)
    protected=raw_decision.copy();protected[fallback]=teacher_decision[fallback];protected[~valid]=-1
    e=angles(pred,teacher);uncorrected,_=directions(x)
    baseline_angles=angles(uncorrected,teacher)
    baseline_good=np.isfinite(x).all(axis=1) & (np.hypot(x[:,[0,2]],x[:,[1,3]])>0).all(axis=1)
    hard_pred,_=decisions(pred,np.zeros_like(angular),teacher_valid);hard_teacher,_=decisions(teacher,np.zeros_like(angular),valid)
    labelmask,labels,truth,q=masks(rows,valid)
    if input_mode=="quantized":
        for step in (0.5,1.0,2.0):labelmask[f"quantization_{step}"]=labels&(q==step)
    target=teacher.reshape(-1,4) if objective=="direction" else coords
    groups=np.asarray([r["group_id"] for r in rows])
    slices={}
    for name,mask in labelmask.items():
        n=int(mask.sum());ng=int(len(set(groups[mask].tolist())));universal=name=="source_invalid";eligible=n>=5 and ng>=5
        labelled_mask=mask&labels
        correct=int(np.sum(labelled_mask&(protected>=0)&(protected==truth)));incorrect=int(np.sum(labelled_mask&(protected>=0)&(protected!=truth)));abstain=int(np.sum(labelled_mask&(protected<0)))
        source_slice=mask&valid
        usable=mask&teacher_valid&baseline_good
        def compare_base(base):
            wrong=int(np.sum(labelled_mask&(base>=0)&(base!=truth)));abs_count=int(np.sum(labelled_mask&(base<0)))
            base_correct=int(np.sum(labelled_mask&(base>=0)&(base==truth)))
            return {"correct":base_correct,"incorrect":wrong,"abstain":abs_count,"accuracy_when_decided":base_correct/(base_correct+wrong) if base_correct+wrong else None,"coverage":(base_correct+wrong)/int(labelled_mask.sum()) if labelled_mask.any() else None,"nonabstaining_source_invalid":int(np.sum(mask&(base>=0))) if universal else None}
        slices[name]={"attempts":n,"groups":ng,"eligible":eligible,"universal_abstention":universal,"correct":correct,"incorrect":incorrect,"abstain":abstain,"false_positive":int(np.sum(labelled_mask&(protected==1)&~truth)),"false_negative":int(np.sum(labelled_mask&(protected==0)&truth)),"correct_abstentions":int(np.sum(mask&(protected<0))) if universal else None,"nonabstentions":int(np.sum(mask&(protected>=0))) if universal else None,"accuracy_when_decided":None if universal or correct+incorrect==0 else correct/(correct+incorrect),"coverage":None if universal or not labelled_mask.any() else (correct+incorrect)/int(labelled_mask.sum()),"cost_per_correct_decision_ns":None,"feature_source_count":int(source_slice.sum()),"feature_source_groups":int(len(set(groups[source_slice].tolist()))),"feature_valid":int(usable.sum()),"mean_angular_error_deg":float(e[usable].mean()) if usable.any() else None,"uncorrected_mean_angular_error_deg":float(baseline_angles[usable].mean()) if usable.any() else None,"baselines":{name:compare_base(base) for name,base in controls.items()}}
    model_mask=valid&good
    labelled_decided=labels&(protected>=0)
    return {"attempts":len(rows),"labelled":int(labels.sum()),"source_valid":int(valid.sum()),"model_valid":int(model_mask.sum()),"fallback_count":int(fallback.sum()),"out_of_training_norm_count":int((valid&out_of_range).sum()),"raw_pre_mse_vs_objective":float(np.mean((raw[model_mask]-target[model_mask])**2)) if model_mask.any() else None,"raw_pre_mse_vs_direction":float(np.mean((raw[model_mask]-teacher.reshape(-1,4)[model_mask])**2)) if model_mask.any() else None,"raw_pre_mse_vs_cartesian":float(np.mean((raw[model_mask]-coords[model_mask])**2)) if model_mask.any() else None,"post_mse":float(np.mean((pred[model_mask]-teacher[model_mask])**2)) if model_mask.any() else None,"mean_angular_error_per_pointer_deg":[float(v) for v in e[model_mask].mean(axis=0)] if model_mask.any() else None,"max_angular_error_per_pointer_deg":[float(v) for v in e[model_mask].max(axis=0)] if model_mask.any() else None,"hard_disagreements":int(np.sum(model_mask&(hard_pred>=0)&(hard_teacher>=0)&(hard_pred!=hard_teacher))),"hard_comparable":int(np.sum(model_mask&(hard_pred>=0)&(hard_teacher>=0))),"protected_correct":int(np.sum(labelled_decided&(protected==truth))),"protected_incorrect":int(np.sum(labelled_decided&(protected!=truth))),"protected_abstain":int(np.sum(labels&(protected<0))),"raw_correct":int(np.sum(labels&(raw_decision>=0)&(raw_decision==truth))),"raw_incorrect":int(np.sum(labels&(raw_decision>=0)&(raw_decision!=truth))),"raw_abstain":int(np.sum(labels&(raw_decision<0))),"slices":slices}

def assess(records):
    reports=[]
    conditions=sorted({r["condition"] for r in records})
    for condition in conditions:
      for family in ["linear","relu64x2"]:
       for objective in ["direction","cartesian"]:
        paired=[r for r in records if r["condition"]==condition and r["family"]==family and r["objective"]==objective and not r["shuffled"] and r["status"]=="ok"]
        shuffled=[r for r in records if r["condition"]==condition and r["family"]==family and r["objective"]==objective and r["shuffled"] and r["status"]=="ok"]
        status="not_applicable_identity" if condition.startswith("identity__") else "inconclusive"
        slices={}
        if len(paired)==5 and len(shuffled)==5 and not condition.startswith("identity__"):
            for name in paired[0]["selection"]["slices"]:
                items=[r["selection"]["slices"][name] for r in paired]
                negatives=[r["selection"]["slices"][name] for r in shuffled]
                if name=="source_invalid": continue
                if any(not x["eligible"] or x["feature_source_count"]<5 or x["feature_source_groups"]<5 or x["feature_valid"]!=x["feature_source_count"] for x in items+negatives):
                    slices[name]={"status":"inconclusive"};continue
                controls=[x["mean_angular_error_deg"] for x in negatives]
                if any(x is None for x in controls): slices[name]={"status":"inconclusive"};continue
                passes=sum(1 for x in items if x["mean_angular_error_deg"] is not None and x["uncorrected_mean_angular_error_deg"] is not None and x["mean_angular_error_deg"]<=0.1*x["uncorrected_mean_angular_error_deg"] and all(x["mean_angular_error_deg"]<v for v in controls))
                slices[name]={"passing_seeds":passes,"status":"pass" if passes>=4 else "fail"}
            status="inconclusive" if any(x["status"]=="inconclusive" for x in slices.values()) else ("pass" if slices and all(x["status"]=="pass" for x in slices.values()) else "fail")
        reports.append({"condition":condition,"family":family,"objective":objective,"scientific_mapping":status,"mapping_slices":slices,"runtime_promotion":"not_evaluated"})
    return reports

def main():
    if np.__version__!="2.3.5": raise RuntimeError("expected NumPy 2.3.5")
    verify_frozen_inputs()
    TARGET.mkdir(parents=True,exist_ok=True)
    infer=subprocess.Popen([str(INFER)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding="utf-8",bufsize=1)
    all_results=[]; selected=[]; started=time.perf_counter()
    for transform in TRANSFORMS:
      for radius in ["fixed","variable"]:
       for input_mode in ["continuous","quantized"]:
        condition=f"{transform}__{radius}__{input_mode}"
        rows={role:read_role(role,radius,input_mode,transform) for role in ROLES}
        data={role:arrays(items) for role,items in rows.items()}
        tx,tc,td,tv,te=data["train"];norm=np.hypot(tc.reshape(-1,2,2)[:,:,0],tc.reshape(-1,2,2)[:,:,1]);train_min=norm[tv].min(axis=0);train_max=norm[tv].max(axis=0)
        sx,sc,sd,sv,se=data["selection"]
        for objective in ["direction","cartesian"]:
         y=td if objective=="direction" else tc
         early_y=data["early"][2] if objective=="direction" else data["early"][1]
         tune_y=data["tuning"][2] if objective=="direction" else data["tuning"][1]
         for shuffled in [False,True]:
          for seed in SEEDS:
           fit_y,fit_mask=shuffled_targets(rows["train"],y,tv,seed) if shuffled else (y,tv)
           for family in ["linear","relu64x2"]:
            name=f"{condition}__{objective}__{'shuffled' if shuffled else 'paired'}__{family}__{seed}"
            t0=time.perf_counter()
            try:
                if family=="linear":
                    candidates=[]
                    for ridge in RIDGES:
                        p,rank=ridge_fit(tx[fit_mask],fit_y[fit_mask],ridge); mask=data["tuning"][3]; mse=float(np.mean((forward(p,data["tuning"][0][mask],family)-tune_y[mask])**2));candidates.append((mse,p,ridge,rank))
                    loss,params,ridge,rank=min(candidates,key=lambda v:(v[0],RIDGES.index(v[2]))); convergence={"tuning_mse":loss,"ridge":ridge,"rank":rank}
                else:
                    mask=data["early"][3];params,convergence=neural_fit(tx[fit_mask],fit_y[fit_mask],data["early"][0][mask],early_y[mask],seed)
                train_seconds=time.perf_counter()-t0
                cal_deg,cal_count=calibration(params,family,rows["calibration"])
                result=evaluate(rows["selection"],params,family,objective,cal_deg,train_min,train_max,input_mode)
                doc=artifact(params,family,objective);payload=json.dumps(doc,separators=(",",":"),allow_nan=False).encode("utf-8");digest=hashlib.sha256(payload).hexdigest()
                indices=np.flatnonzero(sv); query={"artifact":doc,"inputs":sx[indices].tolist()}
                infer.stdin.write(json.dumps(query,separators=(",",":"),allow_nan=False)+"\n");infer.stdin.flush();reply=json.loads(infer.stdout.readline())
                if "error" in reply: raise RuntimeError(reply["error"])
                rust=np.asarray(reply["values"],dtype=np.float64); py=forward(params,sx[indices],family); difference=float(np.max(np.abs(py-rust))) if len(indices) else 0.0
                tolerance=1e-9+1e-10*(float(np.max(np.abs(py))) if len(indices) else 0.0)
                if difference>tolerance: raise RuntimeError(f"cross-runtime difference {difference} exceeds {tolerance}")
                (TARGET/(name+".json")).write_bytes(payload)
                rec={"condition":condition,"objective":objective,"family":family,"seed":seed,"shuffled":shuffled,"status":"ok","artifact":str((TARGET/(name+'.json')).relative_to(ROOT)),"sha256":digest,"parameter_count":sum(int(p.size) for p in params),"artifact_bytes":len(payload),"training_seconds":train_seconds,"convergence":convergence,"calibration_max_per_pointer_deg":cal_deg,"calibration_count":cal_count,"training_norm_min":train_min.tolist(),"training_norm_max":train_max.tolist(),"rust_max_abs_difference":difference,"rust_tolerance":tolerance,"selection":result}
            except (FloatingPointError,RuntimeError,ValueError,np.linalg.LinAlgError) as exc:
                rec={"condition":condition,"objective":objective,"family":family,"seed":seed,"shuffled":shuffled,"status":"failed","error":str(exc),"training_seconds":time.perf_counter()-t0}
            all_results.append(rec)
        paired=[r for r in all_results if r.get("condition")==condition and r.get("status")=="ok" and not r.get("shuffled")]
        def key(r):
            values=r["selection"]["mean_angular_error_per_pointer_deg"]
            complete=r["selection"]["model_valid"]==r["selection"]["source_valid"]
            return (float("inf") if values is None or not complete else sum(values)/2, ["linear","relu64x2"].index(r["family"]),["direction","cartesian"].index(r["objective"]),SEEDS.index(r["seed"]))
        paired=[r for r in paired if math.isfinite(key(r)[0])]
        if paired:
            win=min(paired,key=key); selected.append({"condition":condition,"artifact":win["artifact"],"sha256":win["sha256"],"family":win["family"],"objective":win["objective"],"seed":win["seed"],"selection_mean_angle_deg":key(win)[0],"runtime_promotion":"not_evaluated"})
        print(f"finished {condition}: {len(paired)} paired candidates",flush=True)
        (TARGET/"development-results.json").write_text(json.dumps({"protocol_commit":PROTOCOL,"results":all_results,"selected":selected,"assessment":assess(all_results)},indent=2,allow_nan=False),encoding="utf-8")
    infer.stdin.close();infer.wait(timeout=30)
    print(f"completed {len(all_results)} fits in {time.perf_counter()-started:.1f}s",flush=True)

if __name__=="__main__": main()
