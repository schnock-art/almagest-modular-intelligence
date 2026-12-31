# SPDX-License-Identifier: MPL-2.0
"""Read-only operator campaign audit. Emit aggregate counts only."""
from collections import Counter, defaultdict
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3

from b31_scores import ratio_ci


def audit(root):
    panels = {}
    for path in sorted(root.glob("*/summary.json")):
        summary = json.loads(path.read_bytes())
        if not summary["complete"]:
            print(path.parent.name, "incomplete")
            continue
        uri = path.with_name("exam.sqlite3").as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            assert db.execute("pragma integrity_check").fetchone() == ("ok",)
            records = {i: json.loads(b) for i, b in db.execute("select id,body from results")}
            assert len(records) == summary["records"]
            assert db.execute("select count(*) from raw").fetchone()[0] == summary["inferences"]
        groups = defaultdict(list)
        for row in records.values():
            groups[row["family"]].append(row)
        mode = summary["mode"]
        print(path.parent.name, len(records))
        if mode == "Benchmark":
            outcomes = {i: {k:v for k,v in r.items() if k!="seconds"} for i,r in records.items()}
            size = {"Smoke":100, "Standard":2000, "Comprehensive":10000}[summary["profile"]]
            assert set(outcomes) == {f"{kind}/{i}" for kind in ("scene","units","composition") for i in range(size)}
            panels[size] = outcomes
            for family, rows in groups.items():
                saved = summary["results"][family]
                assert len(rows) == saved["eligible"]
                for field in ("A","B","issued","expected_refusal"):
                    assert sum(r.get(field,False) for r in rows)==saved.get(field,0)
            for prefix in ("scene/", "units/", "composition/"):
                rows = [r for i,r in records.items() if i.startswith(prefix)]
                print(prefix, len(rows), Counter(k for r in rows for k,v in r.items() if v is True))
            print(Counter(r["family"] for r in records.values() if r.get("B") is False))
        if mode == "External":
            print(Counter(k for r in records.values() for k,v in r.items() if v is True))
        if mode == "Memory" and summary["profile"] == "Standard":
            for family,rows in groups.items():
                for n in (1,10,100,1000,10000):
                    cells = [r["arms"] for r in rows if r["n"] == n]
                    assert {r["block"] for r in rows if r["n"]==n} == set(range(8))
                    assert len(cells)==8 and all(c[p]["verified"] for c in cells for p in ("never","fresh","lru"))
                    def effect(a,b):
                        return ratio_ci([(c[a]["wall"],c[b]["wall"]) for c in cells])
                    result = effect("lru","never")
                    print(family,n,*(round(100*x,1) for x in [result["saving"],*result["interval"]]))
                    if family=="stable" and n==1000:
                        for label,estimate in [("F11",result),("F12",effect("never","fresh"))]:
                            print(label,estimate)
                            assert estimate==summary["forecasts"][label]
                        print("setup",sum(c["setup"] for c in cells))
        if mode in ("Development","Audit"):
            if mode=="Development" and len(groups)==14:
                def labels(arm):
                    return {(r["group"],r["gold"]):r["label"] for r in groups[arm]}
                original=labels("three")
                assert len(original)==27
                for arm in ("repeat","reverse"):
                    other=labels(arm)
                    print(arm,"changed",sum(v!=other[k] for k,v in original.items()))
            for arm,rows in groups.items():
                counts=Counter((r["gold"],r["label"]) for r in rows)
                assert {str(k):v for k,v in counts.items()}==summary["results"][arm]["confusion"]
                if mode=="Audit":
                    print(arm,counts,"identity",Counter(r["label"] for r in rows if r["exact"]))
                    if arm=="hybrid":
                        print(summary["results"][arm]["strata"])
                elif len(groups)>5:
                    good=counts["equivalent","same"]
                    bad=counts["meaning changed","different"]
                    print(arm,good,bad,counts["meaning changed","same"],round(50*(good/14+bad/12),1))
    for size, panel in panels.items():
        assert all(panels[10000][i]==r for i,r in panel.items())


if __name__=="__main__":
    audit(Path(os.environ["LOCALAPPDATA"])/"Almagest/Exam31")
