# SPDX-License-Identifier: MPL-2.0
"""Adjudication estimates from complete local records; ancestry-cluster bootstrap."""
from collections import defaultdict
import random
import statistics

def estimate(rows):
    clusters=defaultdict(list)
    for g,v in rows: clusters[str(g)].append(v)
    n=sum(len(v) for v in clusters.values())
    if not n: return dict(eligible=0,rate=None,interval=None)
    groups=[(sum(v),len(v)) for v in clusters.values()]
    rate=sum(x for x,_ in groups)/n
    ci=None
    if len(groups)>1:
        rng=random.Random(55224)
        sample=[]
        for _ in range(500):
            a=b=0
            for x,y in rng.choices(groups,k=len(groups)):
                a+=x;b+=y
            sample.append(a/b)
        sample.sort()
        ci=[sample[12],sample[487]]
    return dict(eligible=n,clusters=len(groups),rate=rate,interval=ci)

def stats(results,mode):
    groups=defaultdict(list)
    for result in results:
        r=result["source"]
        labels={}
        for method,v in result["verdicts"].items():
            labels[method]=v["judgment"] if isinstance(v,dict) else v
        equivalent=labels["direct"]=="equivalent"
        if "gold" in r:
            positive=r["gold"]=="equivalent"
            for m,l in labels.items():
                groups[m+"/exact"].append((r["group"],l==r["gold"]))
                groups[m+("/valid_accepted" if positive else "/nonvalid_accepted")].append((r["group"],l=="equivalent"))
            if r["gold"]=="meaning changed":
                groups["F05_direct_minus_reconstructed"].append((r["group"],int(equivalent)-int(labels["reconstructed"]=="equivalent")))
        if mode=="Representative":
            # Equal cluster inclusion probability. Ratio of weighted sums cancels the common weight.
            if r["state"]=="provisional": groups["F02"].append((r["group"],equivalent))
            if r["state"]=="verified": groups["F03"].append((r["group"],labels["direct"] in ("meaning changed","contradictory")))
            if r["family"]=="spatial": groups["F04"].append((r["group"],equivalent))
        if mode=="AuditSample":
            for s in r["strata"]:
                groups["reserved/"+s+"/equivalent"].append((r["group"],equivalent))
    return {name:estimate(rows) for name,rows in groups.items()}
