"""Slice and paired-control analysis for sealed, test-namespace evaluations."""
import math
from collections import defaultdict
from fractions import Fraction
import numpy as np
from m312_evaluate import nested_grid_bootstrap

def _correct(decision, truth):
    return decision!="abstain" and ((decision=="below")==truth)

def _error(row, field):
    r=row["rust"]; target=r["target_direction"]
    if target is None:return None
    if field=="normalization":return 0.0
    if field=="protected" and r["fallback"]:return 0.0
    if field in ("model","protected"):output=r["model_output"]
    else:
        features=r["uncorrected_features" if field=="uncorrected" else "inverse_features"]
        output=None if features is None else [v for pair in features for v in pair]
    if target is None or output is None:return None
    result=[]
    for i in range(2):
        x,y=output[2*i:2*i+2]; n=math.hypot(x,y)
        if not math.isfinite(n) or n==0:return None
        c,s=target[i];result.append(math.degrees(math.atan2(abs(y/n*c-x/n*s),x/n*c+y/n*s)))
    return sum(result)/2

def _pointer_errors(row):
    r=row["rust"];target=r["target_direction"];output=r["model_output"]
    if target is None or output is None:return None
    errors=[]
    for i in range(2):
        x,y=output[2*i:2*i+2];n=math.hypot(x,y)
        if n==0 or not math.isfinite(n):return None
        c,s=target[i];errors.append(math.degrees(math.atan2(abs(y/n*c-x/n*s),x/n*c+y/n*s)))
    return errors

def slice_predicates():
    return {"all_labelled":lambda r:r["truth"] is not None,"positive":lambda r:r["truth"] is True,"negative":lambda r:r["truth"] is False,
      "near":lambda r:r["truth"] is not None and abs(Fraction(r["exact_separation"])-10)<=Fraction(1,10),
      "away":lambda r:r["truth"] is not None and abs(Fraction(r["exact_separation"])-10)>Fraction(1,10),
      "wraparound":lambda r:r["truth"] is not None,"source_valid":lambda r:r["truth"] is not None and r["rust"]["target_direction"] is not None,
      "source_invalid":lambda r:r["rust"]["target_direction"] is None,
      "resolution_128":lambda r:r["truth"] is not None and r["resolution"]==128,
      "resolution_256":lambda r:r["truth"] is not None and r["resolution"]==256,
      "noisy":lambda r:r["truth"] is not None and r["noise"]>0,
      "noise_free":lambda r:r["truth"] is not None and r["noise"]==0,
      **{f"quantization_{q}":(lambda r,q=q:r["truth"] is not None and r["grid"]==q) for q in (0.5,1.0,2.0)}}

def relevant_group(name,g):
    if name=="positive":return g["class"]=="below"
    if name=="negative":return g["class"]=="at_or_above"
    if name=="near":return g["band"]==0
    if name=="away":return g["band"]!=0
    if name=="resolution_128":return g["resolution"]==128
    if name=="resolution_256":return g["resolution"]==256
    return True

def analyze_model(rows, all_groups, *, mode, repetitions=10000, slice_timings=None):
    """Return per-slice decisions, controls and paired group intervals.

    Input must include every supplied primary group and variant. Do not silently
    drop missing groups or duplicate observations. The separate boundary panel
    is returned separately and never enters primary bootstrap estimates.
    """
    primary=[g for g in all_groups if not g["panel"]];by_id={g["group_id"]:g for g in primary}
    boundary_ids={g["group_id"] for g in all_groups if g["panel"]}
    if len(by_id)!=512 or len(boundary_ids)!=32 or len({g["group_id"] for g in all_groups})!=544:
        return {"status":"inconclusive","reason":"incomplete_or_duplicate_design"}
    if any(g.get("namespace")!="ami.m312.test.v1" for g in all_groups):raise ValueError("production evaluation remains sealed")
    if any(r["group_id"] not in by_id and r["group_id"] not in boundary_ids for r in rows):
        return {"status":"inconclusive","reason":"unknown_group"}
    expected={(g["group_id"],v) for g in primary for v in range(4)}
    observed=[(r["group_id"],r["variant"]) for r in rows if r["group_id"] in by_id]
    if len(observed)!=len(set(observed)) or set(observed)!=expected:
        return {"status":"inconclusive","reason":"missing_or_duplicate_group_variants","missing_observations":sorted(expected-set(observed)),"unexpected_observations":sorted(set(observed)-expected),"duplicate_count":len(observed)-len(set(observed))}
    boundary_observed=[(r["group_id"],r["variant"]) for r in rows if r["group_id"] in boundary_ids]
    boundary_expected={(group,variant) for group in boundary_ids for variant in range(4)}
    if len(boundary_observed)!=len(set(boundary_observed)) or set(boundary_observed)!=boundary_expected:
        return {"status":"inconclusive","reason":"missing_or_duplicate_boundary_variants","missing_observations":sorted(boundary_expected-set(boundary_observed)),"unexpected_observations":sorted(set(boundary_observed)-boundary_expected),"duplicate_count":len(boundary_observed)-len(set(boundary_observed))}
    strata=defaultdict(list);grid={}
    for g in primary:
        strata[g["stratum"]].append(g["group_id"]);grid[g["group_id"]]=[0.5,1.0,2.0][g["index"]%3]
    if set(strata)!=set(range(32)) or any(len(members)!=16 for members in strata.values()):
        return {"status":"inconclusive","reason":"missing_strata"}
    report={}
    for name,predicate in slice_predicates().items():
        if mode=="continuous" and name.startswith("quantization_"):continue
        selected=[r for r in rows if r["group_id"] in by_id and predicate(r)]
        # Restrict only preassigned strata; never infer the universe from outcomes.
        relevant={s:ids for s,ids in strata.items() if relevant_group(name,by_id[ids[0]])}
        per=defaultdict(list)
        for row in selected:per[row["group_id"]].append(row)
        ng=len(per); n=len(selected); universal=name=="source_invalid";eligible=ng>=5 and n>=5
        collisions=defaultdict(list)
        for row in selected:collisions[str(row["rust"]["source"]["xy_px"])].append(row["truth"])
        observation_ids=lambda test:[(r["group_id"],r["variant"]) for r in selected if test(r)]
        details={"fallback":observation_ids(lambda r:r["rust"]["fallback"]),"source_invalid":observation_ids(lambda r:r["rust"]["target_direction"] is None),"model_invalid_given_valid_source":observation_ids(lambda r:r["rust"]["target_direction"] is not None and _pointer_errors(r) is None),"uncorrected_feature_unavailable":observation_ids(lambda r:r["rust"]["target_direction"] is not None and _error(r,"uncorrected") is None),"inverse_feature_unavailable":observation_ids(lambda r:r["rust"]["target_direction"] is not None and _error(r,"known_inverse") is None),"calibration_exceedance":observation_ids(lambda r:(errors:=_pointer_errors(r)) is not None and any(e>r["calibration_deg"][i] for i,e in enumerate(errors)))}
        result={"attempts":n,"groups":ng,"eligible":eligible,"universal_abstention":universal,"routes":{},"paired_intervals":{},"mean_model_angular_error_deg":None,"mean_uncorrected_angular_error_deg":None,"fallback_attempts":len(details["fallback"]),"source_invalid_attempts":len(details["source_invalid"]),"model_invalid_given_valid_source":len(details["model_invalid_given_valid_source"]),"calibration_exceedances":len(details["calibration_exceedance"]),"observation_details":details,"coordinate_collisions":sum(len(v)-1 for v in collisions.values() if len(v)>1),"conflicting_coordinate_collisions":sum(True in v and False in v for v in collisions.values())}
        for route in ("raw","protected","normalization","known_inverse","uncorrected","constant"):
            correct=sum(_correct(r["rust"][route],r["truth"]) for r in selected if r["truth"] is not None)
            incorrect=sum(r["rust"][route]!="abstain" and not _correct(r["rust"][route],r["truth"]) for r in selected if r["truth"] is not None)
            abstain=sum(r["rust"][route]=="abstain" for r in selected)
            result["routes"][route]={"correct":correct,"incorrect":incorrect,"abstain":abstain,"accuracy_when_decided":correct/(correct+incorrect) if correct+incorrect else None,"coverage":(correct+incorrect)/n if n and not universal else None,"nonabstentions_on_universal":n-abstain if universal else None,"cost_per_correct":None}
            measured=(slice_timings or {}).get(name,{}).get(route)
            if not universal and correct and measured is not None:result["routes"][route]["cost_per_correct"]=measured*n/correct
        pairs=[(_error(r,"model"),_error(r,"uncorrected")) for r in selected];pairs=[p for p in pairs if None not in p]
        result["feature_required_count"]=sum(r["rust"]["target_direction"] is not None for r in selected)
        result["feature_evaluable_count"]=len(pairs)
        features={};feature_variants={}
        for group,group_rows in per.items():
            group_pairs=[(_error(r,"model"),_error(r,"uncorrected")) for r in group_rows]
            group_pairs=[p for p in group_pairs if None not in p]
            if group_pairs:
                features[group]=[sum(x for x,_ in group_pairs)/len(group_pairs),sum(y for _,y in group_pairs)/len(group_pairs)]
                feature_variants[group]=sorted(r["variant"] for r in group_rows if _error(r,"model") is not None and _error(r,"uncorrected") is not None)
        result["feature_group_means"]=features
        result["feature_group_variants"]=feature_variants
        protected_features={};protected_variants={}
        for group,group_rows in per.items():
            valid_rows=[r for r in group_rows if _error(r,"protected") is not None and _error(r,"uncorrected") is not None]
            if valid_rows:
                protected_features[group]=[sum(_error(r,"protected") for r in valid_rows)/len(valid_rows),sum(_error(r,"uncorrected") for r in valid_rows)/len(valid_rows)]
                protected_variants[group]=sorted(r["variant"] for r in valid_rows)
        result["protected_feature_group_means"]=protected_features
        result["protected_feature_group_variants"]=protected_variants
        protected_all=[_error(r,"protected") for r in selected];protected_all=[x for x in protected_all if x is not None]
        result["mean_protected_angular_error_deg"]=sum(protected_all)/len(protected_all) if protected_all else None
        if pairs:
            result["mean_model_angular_error_deg"]=sum(x for x,_ in pairs)/len(pairs)
            result["mean_uncorrected_angular_error_deg"]=sum(y for _,y in pairs)/len(pairs)
        q=float(name.split("_")[1]) if name.startswith("quantization_") else None
        feature_values={g:(tuple(features[g]) if g in features else None) for ids in relevant.values() for g in ids}
        result["feature_vs_uncorrected_interval"]=nested_grid_bootstrap(feature_values,relevant,grid,grid=q,repetitions=repetitions,observation_counts={g:len(per.get(g,[])) for ids in relevant.values() for g in ids}) if eligible and not universal else {"status":"inconclusive","reason":"features_undefined_or_insufficient","interval":None}
        result["feature_comparators"]={}
        for route in ("model","protected"):
          for baseline in ("normalization","known_inverse","uncorrected"):
            baseline_pairs={}
            for group,group_rows in per.items():
                values=[(_error(r,route),_error(r,baseline)) for r in group_rows]
                values=[p for p in values if None not in p]
                if values:baseline_pairs[group]=(sum(x for x,_ in values)/len(values),sum(y for _,y in values)/len(values))
            values={g:baseline_pairs.get(g) for ids in relevant.values() for g in ids}
            result["feature_comparators"][f"{route}_vs_{baseline}"]=nested_grid_bootstrap(values,relevant,grid,grid=q,repetitions=repetitions,observation_counts={g:len(per.get(g,[])) for ids in relevant.values() for g in ids}) if eligible and not universal else {"status":"inconclusive","reason":"features_undefined_or_insufficient","interval":None}
        for route in ("raw","protected"):
          for baseline in ("normalization","known_inverse"):
            for metric in (("nonabstention",) if universal else ("correct","incorrect","abstain")):
                values={};obs={}
                for ids in relevant.values():
                    for group in ids:
                        group_rows=per.get(group,[]);obs[group]=len(group_rows)
                        if not group_rows:values[group]=None;continue
                        def indicator(r,key):
                            decision=r["rust"][key]
                            if metric=="nonabstention":return int(decision!="abstain")
                            if metric=="abstain":return int(decision=="abstain")
                            if metric=="correct":return int(_correct(decision,r["truth"]))
                            return int(decision!="abstain" and not _correct(decision,r["truth"]))
                        values[group]=(sum(indicator(r,route) for r in group_rows)/len(group_rows),sum(indicator(r,baseline) for r in group_rows)/len(group_rows))
                result["paired_intervals"][f"{route}_vs_{baseline}_{metric}"]=nested_grid_bootstrap(values,relevant,grid,grid=q,repetitions=repetitions,observation_counts=obs) if eligible else {"status":"inconclusive","reason":"insufficient_eligible_data","estimate":None,"interval":None}
        if eligible:
            for baseline in ("normalization","known_inverse"):
                a=result["routes"]["protected"];b=result["routes"][baseline]
                result.setdefault("quality_gate",{})[baseline]=("pass" if (a["nonabstentions_on_universal"]<=b["nonabstentions_on_universal"] if universal else a["incorrect"]<=b["incorrect"] and a["abstain"]<=b["abstain"]) else "fail")
        else:result["quality_gate"]="inconclusive"
        report[name]=result
    boundary=[r for r in rows if r["group_id"] not in by_id]
    boundary_report={}
    for route in ("raw","protected","normalization","known_inverse","uncorrected","constant"):
        boundary_report[route]={"correct":sum(_correct(r["rust"][route],r["truth"]) for r in boundary if r["truth"] is not None),"incorrect":sum(r["rust"][route]!="abstain" and not _correct(r["rust"][route],r["truth"]) for r in boundary if r["truth"] is not None),"abstain":sum(r["rust"][route]=="abstain" for r in boundary)}
    return {"status":"ok","slices":report,"boundary_attempts":len(boundary),"boundary_labelled":sum(r["truth"] is not None for r in boundary),"boundary_routes":boundary_report,"boundary_float_truth_disagreements":[(r["group_id"],r["variant"]) for r in boundary if r["truth"] is not None and r["rust"]["float_label"] is not None and r["truth"]!=r["rust"]["float_label"]],"boundary_fallback_observations":[(r["group_id"],r["variant"]) for r in boundary if r["rust"]["fallback"]],"boundary_source_invalid_observations":[(r["group_id"],r["variant"]) for r in boundary if r["rust"]["target_direction"] is None]}

def runtime_gate(paired_reports,slice_name):
    if len(paired_reports)!=5:return {"status":"inconclusive","reason":"missing_seed"}
    passes=0
    for report in paired_reports:
        s=report["slices"][slice_name]
        if not s["eligible"]:return {"status":"inconclusive","reason":"slice_ineligible"}
        if s["universal_abstention"]:
            if any(s["quality_gate"][b]!="pass" for b in ("normalization","known_inverse")):return {"status":"fail","reason":"universal_abstention_quality"}
            continue
        routes=s["routes"];costs=[routes[x]["cost_per_correct"] for x in ("protected","normalization","known_inverse")]
        if any(x is None for x in costs):return {"status":"inconclusive","reason":"slice_timing_or_correct_count_missing"}
        if all(s["quality_gate"][b]=="pass" for b in ("normalization","known_inverse")) and costs[0]<costs[1] and costs[0]<costs[2]:passes+=1
    if paired_reports[0]["slices"][slice_name]["universal_abstention"]:return {"status":"quality_pass","cost":"not_applicable"}
    return {"status":"pass" if passes>=4 else "fail","passing_seed_records":passes,"independence":"duplicate deterministic artifacts are not independent runs"}

def mapping_gate(paired_reports,shuffled_reports,slice_name):
    """M3.1 feature gate, retaining five seed records and empty-slice rules."""
    if len(paired_reports)!=5 or len(shuffled_reports)!=5:return {"status":"inconclusive","reason":"missing_seed"}
    p=[r["slices"][slice_name] for r in paired_reports];s=[r["slices"][slice_name] for r in shuffled_reports]
    if all(x["universal_abstention"] for x in p+s):return {"status":"not_applicable_source_invalid","reason":"assess_abstention_separately"}
    if any(not x["eligible"] or x["mean_model_angular_error_deg"] is None or x["mean_uncorrected_angular_error_deg"] is None or x["feature_evaluable_count"]!=x["feature_required_count"] for x in p+s):return {"status":"inconclusive","reason":"missing_slice_or_features"}
    control=[x["mean_model_angular_error_deg"] for x in s]
    successes=sum(x["mean_model_angular_error_deg"]<=0.1*x["mean_uncorrected_angular_error_deg"] and all(x["mean_model_angular_error_deg"]<c for c in control) for x in p)
    return {"status":"pass" if successes>=4 else "fail","passing_seed_records":successes,"independence":"deterministic duplicate seeds are not independent runs"}

def shuffled_feature_interval(paired_report,shuffled_report,slice_name,all_groups,repetitions=10000,route="model"):
    a=paired_report["slices"][slice_name];b=shuffled_report["slices"][slice_name]
    if not a["eligible"] or not b["eligible"]:return {"status":"inconclusive","reason":"insufficient_slice"}
    prefix="protected_feature" if route=="protected" else "feature"
    ga=a[prefix+"_group_means"];gb=b[prefix+"_group_means"]
    relevant={};grid={}
    for g in all_groups:
        if g["panel"]:continue
        if not relevant_group(slice_name,g):continue
        relevant.setdefault(g["stratum"],[]).append(g["group_id"]);grid[g["group_id"]]=[0.5,1.0,2.0][g["index"]%3]
    va=a[prefix+"_group_variants"];vb=b[prefix+"_group_variants"]
    values={g:((ga[g][0],gb[g][0]) if g in ga and g in gb and va[g]==vb[g] else None) for ids in relevant.values() for g in ids}
    q=float(slice_name.split("_")[1]) if slice_name.startswith("quantization_") else None
    return nested_grid_bootstrap(values,relevant,grid,grid=q,repetitions=repetitions)
