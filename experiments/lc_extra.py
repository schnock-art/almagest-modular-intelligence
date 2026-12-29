# SPDX-License-Identifier: MPL-2.0
"""Registered shortcut challenge."""

import json
from collections import Counter
from lc_questions import plan, profile
from lc_world import world, episode
from lc_review import estimate
from lc_language import interpret, PAIRS
from m314_store import ROOT


def shortcut(w, preview=False):
    ids, groups = profile(w)
    if not ids or not w["complete"]:
        return ids, None, None
    if len(groups) == 1:
        return ids, next(iter(groups)), None
    for q in sorted(w["questions"], key=lambda q: q["cost"]):
        if q["private"]:
            continue
        if preview:
            if q["name"] == "compare previews":
                return ids, None, q["name"]
            continue
        table = {}
        for i in ids:
            v = q["values"][i]
            if table.setdefault(v, w["goal"][i]) != w["goal"][i]:
                break
        else:
            return ids, None, q["name"]
    return ids, None, None


def challenge():
    c = Counter()
    diff = []
    for seed in range(650000, 650128):
        d = 0
        for f in range(14):
            w, a, y = world(seed, f, "balanced")
            if (seed + f) % 2:
                qs = {q["name"]: q for q in w["questions"]}
                qs["compare previews"]["values"] = qs["which pair"]["values"]
                qs["which group"]["values"] = list(w["goal"])
            results = {}
            for method in ("direct", "error", "preview", "shortcut"):
                p = (
                    shortcut(w, method == "preview")
                    if method in ("preview", "shortcut")
                    else plan(w, method, seed)
                )
                r = episode(w, a, y, p)
                c[method] += r[0]
                c[method + "_effort"] += r[3]
                results[method] = r[0]
            d += results["shortcut"] - results["error"]
        diff.append(d)
    for filename in ("lc-author-a.json", "lc-author-b.json"):
        for act, obj, text in json.loads(
            (ROOT / "fixtures/l4c" / filename).read_bytes()
        ):
            if text not in [s.format(obj) for s in PAIRS[act]]:
                p = interpret(text)
                c["unique_wording"] += 1
                c["faithful"] += p["objects"] == [obj] and p["act"] == act
    probes = [
        "Do not draw a flower.",
        "Suppose you drew a tree.",
        "She said 'draw a tree'.",
        "A circle would look good here.",
        "Draw a flower and attach a melody.",
        "Draw a circle and lock the gate.",
    ]
    return dict(
        totals=c,
        contrast=estimate(diff, [14] * 128),
        probes=list(map(interpret, probes)),
    )


if __name__ == "__main__":
    print(json.dumps(challenge(), indent=2))
