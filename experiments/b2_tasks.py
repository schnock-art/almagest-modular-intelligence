# SPDX-License-Identifier: MPL-2.0
"""Original synthetic typed tasks. The solver receives only public."""

from math import hypot
from random import Random
from b2_store import key

FAMILIES = "arithmetic units geometry spatial graph exclusion logic quantifier roles correction history grade dialogue missing unsupported ambiguity withdrawal".split()


def task(index, variant=0):
    if index < 0 or variant not in (0, 1):
        raise ValueError("index")
    f = FAMILIES[index % len(FAMILIES)]
    seed = index // len(FAMILIES)
    a, b = seed + 2, variant + 1
    labels = list("ABCD")
    Random(seed).shuffle(labels)
    x, y, z, w = labels
    colors = ["red", "gold"]
    left, right = colors[variant], colors[1 - variant]

    def row(text, e, answer, rule, alternatives=None):
        return dict(
            public=dict(text=text, evidence=e),
            intent=dict(family=f, variant=variant, scope=rule),
            reference=answer,
            alternatives=alternatives or [],
            source="B2/tasks/1",
            seed=seed,
            permutation=labels,
            permissions=[],
            lineage=["world", seed],
            status="generated",
        )

    if f == "arithmetic":
        return row(f"Add {a} and {b}.", {}, a + b, "sum")
    if f == "units":
        return row(
            f"Convert {a} metres to " + ["cm", "mm"][variant],
            {},
            a * 10 ** (2 + variant),
            "length",
        )
    if f == "geometry":
        return row(
            "Is this a right triangle?",
            [3 * a, 4 * a, 5 * a + variant],
            not variant,
            "right",
        )
    if f == "spatial":
        return row(
            "Which point is leftmost?",
            {x: a, y: a + 1 - 2 * variant},
            [x, y][variant],
            "min-x",
        )
    if f == "graph":
        return row(
            f"Can {x} reach {z}?",
            [[x, y], [y, z] if not variant else [z, y]],
            not variant,
            "path",
        )
    if f == "exclusion":
        return row(
            "Select all " + ("except " if variant else "") + "red flowers.",
            {x: "red", y: "gold"},
            [[x], [y]][variant],
            "include" if not variant else "exclude",
        )
    if f == "logic":
        return row(
            ["Are both true?", "Is either true?"][variant],
            [True, False],
            bool(variant),
            "any" if variant else "all",
        )
    if f == "quantifier":
        return row("Is every flower red?", ["red", left], not variant, "forall")
    if f == "roles":
        return row(f"Paint {x} {left}. Protect {y}.", {}, y, "protected")
    if f == "correction":
        return row(f"Use {left}. Actually use {right}.", {}, right, "replace")
    if f == "history":
        return row("What was the first ink?", [left, right], left, "original")
    if f == "grade":
        return row(
            "Within tolerance inclusive?",
            dict(distance=a + variant, limit=a),
            not variant,
            "threshold",
        )
    if f == "dialogue":
        return row(
            "Which ink now?",
            ["Ink?", "Use " + left, "Replace with " + right],
            right,
            "current",
        )
    if f == "missing":
        return row(
            f"What colour is {x}?",
            {x: left} if variant else {},
            left if variant else "unknown",
            "lookup",
        )
    if f == "unsupported":
        return row(
            f"Deliver a physical {'gold' if variant else 'red'} flower.",
            {},
            "refuse",
            "no physical port",
        )
    if f == "ambiguity":
        return row(
            "Identify the red flower.",
            {x: "red", y: left},
            x if variant else "clarify",
            "unique",
            [] if variant else [x, y],
        )
    return row(
        ["Stop drawing.", "She said 'stop drawing'."][variant],
        {},
        "quote" if variant else "cancel",
        "speaker",
    )


def independent(t):
    p = t["public"]
    e, s = p["evidence"], p["text"]
    import re

    f = t["intent"]["family"]
    if f == "arithmetic":
        return sum(map(int, re.findall("[0-9]+", s)))
    if f == "units":
        return int(s.split()[1]) * (100 if s.endswith("cm") else 1000)
    if f == "geometry":
        return hypot(*e[:2]) == e[2]
    if f == "spatial":
        return min(e, key=e.get)
    if f == "graph":
        start, end = s[:-1].split()[1::2]
        reached = {start}
        for _ in range(len(e)):
            reached.update(v for u, v in e if u in reached)
        return end in reached
    if f == "exclusion":
        return [k for k, v in e.items() if (v == "red") != ("except" in s)]
    if f == "logic":
        return (any if "either" in s else all)(e)
    if f == "quantifier":
        return set(e) == {"red"}
    if f == "roles":
        return s[:-1].split("Protect ")[1]
    if f == "correction":
        return s[:-1].split()[-1]
    if f == "history":
        return e[0]
    if f == "grade":
        return e["limit"] - e["distance"] >= 0
    if f == "dialogue":
        return e[-1].split()[-1]
    if f == "missing":
        return e.get(s[-2], "unknown")
    if f == "unsupported":
        return "refuse" if "physical" in s else "unknown"
    if f == "ambiguity":
        hits = [k for k in e if e[k] == "red"]
        return hits[0] if len(hits) == 1 else "clarify"
    if f == "withdrawal":
        return "quote" if "said" in s else "cancel"
    raise ValueError("family")


def checked(index, variant):
    t = task(index, variant)
    if key(independent(t)) != key(t["reference"]):
        raise ValueError("reference")
    t["status"] = "reference-checked"
    return t


def build(store, start, count, offline=False):
    ids = []
    for j in range(start, start + count):
        i, v = divmod(j, 2)
        store.group(["world", i // 17])
        rid, _ = store.get(
            "task",
            dict(index=i, variant=v, generator=1),
            None if offline else lambda: checked(i, v),
        )
        ids.append(rid)
    req = dict(start=start, count=count, generator=1)
    return store.get(
        "manifest", req, None if offline else lambda: dict(count=count), ids
    )[0]
