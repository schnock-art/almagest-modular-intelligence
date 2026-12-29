# SPDX-License-Identifier: MPL-2.0
"""Recompute denotations independently, verify held-out totals and deterministic replay."""

import json, sys
from collections import Counter
from ling_trial import records, block
from ling_world import FRAMES, FAMILIES
from ling_review import review
from ling_extra import supplement
from ling_repair import panel as binding
from m314_store import ROOT


def reference(item, world):
    op, subject, color, n, ref = item["goal"]
    if op == "unit":
        return str(n * dict(zip(("m:cm", "min:s"), (100, 60)))[ref])
    if op == "artwork":
        return [n, color, subject]
    flags = []
    for shade, x, t in world["objects"]:
        keep = shade == color
        if ref:
            anchor = world["anchors"][int(ref[-1])]
            if op == "reference":
                assert anchor["visible"]
            axis = t - anchor["time"] if op == "time" else x - anchor["x"]
            keep = keep and axis * (1 if ref[:-1] in ("after", "right") else -1) > 0
        flags.append(keep)
    if op == "none":
        return not any(flags)
    if op == "except":
        return flags.count(False)
    if op == "condition" and n > len(flags):
        return "skip"
    k = flags.count(True)
    if op == "lower":
        return not k < n
    if op == "upper":
        return not k > n
    if op == "exact":
        return not (k > n or k < n)
    return k


def strip(row):
    for x in row["items"]:
        x.pop("parse_ns")
    return row


def audit(n):
    tally = Counter()
    for split in ("stable", "fresh"):
        for i, row in enumerate(records(n, split)):
            original = json.loads(json.dumps(block(split, i)))
            assert strip(row) == strip(original)
            assert len({(x["family"], x["slot"]) for x in row["items"]}) == len(
                FAMILIES
            ) * len(FRAMES)
            for x in row["items"]:
                assert json.dumps(x["truth"]) == json.dumps(
                    [reference(x, w) for w in row["worlds"]]
                )
                for r in x["residual"]:
                    assert x["wording"][slice(*r["span"])] == r["text"]
                tally[split] += 1
                if split == "fresh":
                    a = x["scores"]["strict"]
                    tally["faithful"] += a["faith"]
                    tally["reference_values"] += len(x["truth"])
                    if a["faith"]:
                        assert a["counter"] and a["exact"] and a["match"]

    def saved(tag):
        return json.loads((ROOT / f"docs/l4a-{tag}.json").read_text())

    report = review(n)
    assert report["arms"]["strict"]["faith"] == tally["faithful"]
    if n == "1":
        assert json.loads(json.dumps(report)) == saved("results")
    assert supplement() == saved("extra") and binding() == saved("repair")
    return tally


if __name__ == "__main__":
    print(audit(sys.argv[1]))
