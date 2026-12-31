# SPDX-License-Identifier: MPL-2.0
"""Matched comparisons. Missing populations remain unavailable."""
import json
import random
from collections import defaultdict
from b2_store import key
from b221 import metrics


def ratio_ci(pairs):
    if not pairs or any(y<=0 for x,y in pairs): return None
    def stat(sample):
        return 1-sum(x for x,y in sample)/sum(y for x,y in sample)
    rng=random.Random(73101)
    estimates=sorted(stat(rng.choices(pairs,k=len(pairs))) for _ in range(1000))
    return dict(saving=stat(pairs),blocks=len(pairs),interval=[estimates[25],estimates[974]],
                numerator_s=sum(x for x,y in pairs),denominator_s=sum(y for x,y in pairs))


def sibling(root,identity,stage):
    spec=dict(identity,mode=stage)
    folder=root/(stage+"-"+spec["profile"]+"-"+key(spec)[:10])
    path=folder/"summary.json"
    if not path.is_file(): return {}
    summary=json.loads(path.read_bytes())
    return summary if summary["complete"] else {}


def selected(root,identity):
    selection=sibling(root,identity,"Selection")
    choices=selection.get("results",{})
    eligible=[arm for arm,r in choices.items() if r["balanced"] is not None and
              arm not in ("exact","normalized","arithmetic","hybrid","reverse","repeat")]
    if eligible: return min(eligible,key=lambda arm:(-choices[arm]["balanced"],arm))


def qualified(root,identity):
    arm=selected(root,identity)
    if not arm: return None
    for stage in ("Calibration","Heldout"):
        if not sibling(root,identity,stage).get("results",{}).get(arm,{}).get("gate"):
            return None
    return arm


def forecasts(db,folder,complete):
    identity=json.loads((folder/"manifest.json").read_bytes())
    result={f"F{i:02}":None for i in range(1,13)}
    if not complete: return result
    groups=defaultdict(list)
    for body, in db.execute("select body from results"):
        row=json.loads(body)
        groups[row["family"]].append(row)
    mode=identity["mode"]
    if mode=="Memory":
        windows=[r["arms"] for r in groups["stable"] if r["n"]==1000]
        if all(x[k]["verified"] for x in windows for k in ("fresh","never","lru")):
            for number,a,b in [("F11","lru","never"),("F12","never","fresh")]:
                result[number]=ratio_ci([(x[a]["wall"],x[b]["wall"]) for x in windows])
    if mode=="Heldout":
        arm=selected(folder.parent,identity)
        def score(name,domain=None):
            return metrics([r for r in groups[name] if not r["exact"] and
                            (domain is None or r["domain"]==domain)])["balanced"]
        def delta(a,b):
            if None not in (a,b): return 100*(a-b)
        if arm:
            result["F01"]=score(arm)
            result["F05"]=delta(score(arm,"arithmetic"),score(arm,"correction"))
        if identity["model"]=="gemma3:4b":
            result["F02"]=delta(score("three"),score("frozen"))
        bad=[r for r in groups["hybrid"] if r["gold"]=="meaning changed"]
        if bad: result["F04"]=[sum(r["label"]=="same" for r in bad),len(bad)]
    if mode=="Representative":
        arm=qualified(folder.parent,identity)
        spatial=[r for r in groups[arm] if r["domain"]=="spatial"]
        if spatial: result["F06"]=[sum(r["label"]=="same" for r in spatial),len(spatial)]
    return result
