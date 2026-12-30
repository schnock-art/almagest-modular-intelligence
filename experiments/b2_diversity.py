# SPDX-License-Identifier: MPL-2.0
"""Independent operation witness, lexical diversity and load sensitivity."""

import re, json
from collections import Counter
from b2_quality import data, normal
from b2_store import Store
from b2_model import intention


def study():
    s = Store(scope="calibration")
    with s.transaction():
        rows = data(s)
    s.close()
    words = set()
    shapes = set()
    previous = set()
    history = []
    raw = set()
    counts = Counter()
    groups = set()
    by = {}
    for i in range(1000, 1100):
        for r in rows:
            if r["i"] != i:
                continue
            t = r["t"]
            if t:
                raw.add(t)
            if not r["ok"]:
                continue
            op, x, y = intention(i)
            a, b = map(int, re.findall("[0-9]+", t))
            add = bool(re.search(r"\+|sum|add|plus", t.lower()))
            assert (a + b if add else sum(a for _ in range(b))) == (
                x + y if op == "add" else x * y
            )
            assert add == (op == "add")
            counts[r["style"] + "_" + op] += 1
            groups.add(i)
            words.add((i, normal(t)))
            shape = re.sub("[0-9]+", "#", normal(t))
            shapes.add(shape)
            previous.add(t)
        if i % 20 == 19:
            history.append([i - 999, len(groups), len(words), len(shapes)])
    for k in (1, 4):
        subset = [r for r in rows if r["i"] > 1000 and r["i"] < 1100 and r["k"] == k]
        seconds = sum(r["r"]["ns"] for r in subset if not r["j"]) / 1e9
        by[k] = [len(set((r["i"], normal(r["t"])) for r in subset if r["ok"])), seconds]
    return dict(
        parsed_exact=len(raw),
        accepted_exact=len(previous),
        by_style=counts,
        cumulative=history,
        without_first_group=by,
    )


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
