"""Operator-approved fixture scoring. Labels and group identities stay in the evaluator."""

import json
from collections import defaultdict
from statistics import mean
from engine import Engine
from sources import replay

KINDS = {"photographed_panel", "physical_instrument", "licensed_image", "rendered"}


def evaluate(manifest):
    groups = defaultdict(list)
    seen = {}
    splits = {}
    with Engine() as engine:
        for line in manifest.read_text(encoding="utf8").splitlines():
            entry = json.loads(line)
            group, kind, split = entry["group"], entry["kind"], entry["split"]
            if (
                not group
                or kind not in KINDS
                or split not in ("development", "calibration", "pilot")
            ):
                raise ValueError(
                    "only grouped pilot, calibration and development records are allowed"
                )
            if splits.setdefault(group, (kind, split)) != (kind, split):
                raise ValueError("capture group spans partitions")
            path = manifest.parent / entry["replay"]
            index = entry["index"]
            digest = json.loads(path.read_text().splitlines()[index])["sha256"]
            if seen.setdefault(digest, group) != group:
                raise ValueError("repeated image across groups")
            item = next(x for i, x in enumerate(replay(path)) if i == index)
            result = engine.run(item, entry["question"])
            expected = entry["answer"]
            actual = result.get("answer")
            loss = 0 if actual == expected else 1 if actual is None else 10
            groups[group].append(loss)
    return [
        dict(kind=k, split=s, groups=len(ids), loss=mean(mean(groups[g]) for g in ids))
        for k, s in sorted(set(splits.values()))
        for ids in [[g for g, v in splits.items() if v == (k, s)]]
    ]
