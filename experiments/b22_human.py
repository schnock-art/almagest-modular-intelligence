# SPDX-License-Identifier: MPL-2.0
"""Private blind rating exchange. No participant contact."""
import argparse
from collections import Counter
import json
from pathlib import Path
from b22_review import corpus, LABELS, key, ROOT
from b22_analysis import estimate


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("exchange", type=Path)
    p.add_argument("--ratings", type=Path)
    a = p.parse_args()
    dest = a.exchange.resolve()
    if any((d/".git").exists() for d in dest.parents) or a.source.resolve() in dest.parents:
        p.error("use separate private storage")
    rows = {key(["blind",r["id"]]):r for r in corpus(a.source.resolve(),"AuditSample",5522)}
    if a.ratings is None:
        with dest.open("x",encoding="utf8") as out:
            for token,r in sorted(rows.items()):
                out.write(json.dumps(dict(token=token,expression=r["text"],context=r["context"],
                                          reference=r["reference"]))+"\n")
        return
    ratings = {}
    for line in a.ratings.read_text(encoding="utf-8-sig").splitlines():
        rec = json.loads(line)
        token = rec["token"]
        if token not in rows or token in ratings or rec["label"] not in LABELS or not rec["provenance"]:
            p.error("invalid or duplicate rating")
        ratings[token] = rec
    if set(ratings)!=set(rows):
        p.error("complete reconciled audit ratings required")
    outputs = {}
    for s in ("verified","strict_rejection","provisional","disputed","rejected","unassessed"):
        panel = [(r["group"],ratings[t]["label"]) for t,r in rows.items() if s in r["strata"]]
        outputs[s] = dict(labels=Counter(l for _,l in panel),
                          equivalent=estimate([(g,l=="equivalent") for g,l in panel]),
                          incorrect=estimate([(g,l in ("meaning changed","contradictory")) for g,l in panel]))
    with dest.open("x",encoding="utf8") as out:
        json.dump(dict(evidence="human, operator-attested",strata=outputs),out,indent=2)


if __name__=="__main__":
    main()
