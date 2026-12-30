# SPDX-License-Identifier: MPL-2.0
"""Descriptive checks under the separately registered target-order control."""

from collections import Counter
from random import Random
import json, re
from m314_store import digest, ROOT
from rc_review import estimate
from rc_trial import samples
from rc_world import internal
from rc_roles import parse, baseline, OTHER, mentions
from rc_state import history, instructions


def study():
    path = ROOT / "fixtures/l4c1/c1-order.json"
    data = path.read_bytes()
    assert digest(data) == (ROOT / "docs/l4c1-order.sha256").read_text().strip()
    counts = Counter()

    def tally(y, t, key):
        for m in ("last", "first", "neg", "frozen", "selected", "raw"):
            v = (
                parse(t, guard=m == "selected")["target"]
                if m in ("selected", "raw")
                else baseline(t, m)
            )
            counts[key + "_" + m] += v == y
        counts[key + "_n"] += 1
        return int(parse(t)["target"] == y) - int(baseline(t, "last") == y)

    def order(t):
        return [m["value"] for m in mentions(t.lower(), False)]

    diff = []
    for y, a, b in json.loads(data):
        if order(a) != [y, OTHER[y]] or order(b) != [OTHER[y], y]:
            counts["invalid"] += 1
            continue
        diff.append(tally(y, a, "early") + tally(y, b, "late"))
    assert len(diff) + counts["invalid"] == 48
    for _, f, y, t, _ in samples():
        counts["overlap"] += t == internal(f, y)
        if f == "correct" and sorted(order(t)) == ["blue", "red"]:
            tally(y, t, "old_early" if order(t)[0] == y else "old_late")
        if f in ("extra", "filler"):
            words = re.findall("[a-z]+", t.lower())
            vocab = set(
                "i the a my please flowers flower petal petals five ring in red blue choose pick make want use thanks thank you yes".split()
            )
            counts[f + "_unknown"] += bool(set(words) - vocab)
            counts[f + "_suffix"] += bool(
                re.search(r"\b(red|blue)\b(?: petals| flowers)?\s+[a-z]", t.lower())
            )
    for seed in range(740000, 740128):
        for axis in range(3):
            seq = instructions(seed, axis)
            last_only = history(seq[-1:])[-1]
            counts["single_last_axis"] += last_only == history(seq)[-1]
        lines = [instructions(seed, j) for j in range(3)]
        rng = Random(seed)
        seq = [rng.choice(lines)[i] for i in range(16)]
        expected = tuple(
            next((s.split()[-1] for s in reversed(seq) if s in family), "red")
            for family in lines
        )
        assert history(seq)[-1] == expected
        counts["mixed_last_axis"] += history(seq[-1:])[-1] == expected
    return dict(totals=counts, contrast=estimate(diff, [2] * len(diff)))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
