"""Post-run ablations and bounded composition. Keep independent of the frozen controller."""

from collections import Counter
import json, subprocess
from a12 import BENCH, program, exchange
from a42_review import blocks
from a42_study import FAMILIES, misleading
from analog_world import wake, show, paired, stream, reference, direct
from analog import (
    recipe,
    compatible,
    execute,
    bind,
    acquire,
    retrieve,
    view,
    profile,
    transfer,
)


def feasible(w, k):
    s = k.scene
    actual = execute(w, bind(k.code, s, s.root, s.limit if k.goal == "spread" else 1))
    assert actual == direct(s, k.goal)


def ablate(w, rows):
    result = {}
    for label in ("tricky", "wake"):
        counts = Counter()
        for b, block in enumerate(rows):
            for j, item in enumerate(block["rows"]):
                seed = 970000 + b * 100 + j * 10
                for m in range(1 if label == "tricky" else 3):
                    if label == "tricky":
                        s, _, t = paired(seed + j, FAMILIES[j])
                        bank, g, q = misleading(seed, s, t), "spread", item[label]
                    else:
                        bank, t, g, _ = wake(seed + 5 + m, FAMILIES[j], m)
                        q = item[label][m]
                    semantics = []
                    prefilter = []
                    for i, k in enumerate(bank):
                        feasible(w, k)
                        counts["source_replays"] += 1
                        if compatible(k, t, g):
                            semantics.append(i)
                            a, bv = view(k.scene, g), view(t, g)
                            if len(a[0]) == len(bv[0]) and Counter(
                                profile(a).values()
                            ) == Counter(profile(bv).values()):
                                prefilter.append(i)
                    for name, ids in [
                        ("semantics", semantics),
                        ("prefilter", prefilter),
                    ]:
                        counts[name + "_hits"] += bool(ids and ids[0] in q["valid"])
                        counts[name + "_picks"] += bool(ids)
                        counts[name + "_available"] += len(ids)
                    # Compare generic execution when correspondence is unnecessary.
                    independent = execute(
                        w, bind(recipe(g), t, t.root, t.limit if g == "spread" else 1)
                    )
                    counts["fresh_correct"] += independent == q["truth"]
                    counts["same_recipe_without_map"] += bool(
                        not q["valid"] and semantics
                    )
                    counts["correct_without_donor"] += bool(
                        not q["valid"] and independent == q["truth"]
                    )
        result[label] = counts
    return result


def harder(w):
    result = Counter()
    for i in range(48):
        # One directed ring vs two disjoint triangles behind a common hub.
        a = [(0, x, 3) for x in range(1, 7)]
        full = a + [(x, 1 + x % 6, 3) for x in range(1, 7)]
        broken = a + [(x, x - 2 if x % 3 == 0 else x + 1, 3) for x in range(1, 7)]
        t = show(full, 7, stream(998000 + i, "task"))
        bank = [
            acquire(
                show(full if j == 0 else broken, 7, stream(998000 + i, str(j))),
                "spread",
            )
            for j in range(12)
        ]
        stream(998000 + i, "mix").shuffle(bank)
        choices, records, work = retrieve(bank, t, "spread")
        assert work["filtered"] == 12 and not work.get("cuts", 0)
        valid = [j for j, k in enumerate(bank) if reference(k.scene, t, "whole")]
        assert len(valid) == 1
        for method, j in choices.items():
            result[method] += int(j in valid)
        k = choices["goal"]
        assert execute(w, transfer(bank[k], t, "spread", records[k]["witness"])) == 6
    return result


def compose(w):
    # One immediate fragment and one reach fragment. Reuse image sets before count.
    s, t, u = paired(998200, "pipeline")
    bank = [acquire(s, "spread")]
    # Use the observed number of immediate roles to construct an authored local fragment.
    degree = sum(a == t.root for a, b in t.edges())
    bank.append(
        acquire(
            show(
                [(0, j + 1, 3) for j in range(degree)],
                degree + 1,
                stream(998201, "frag"),
            ),
            "near",
        )
    )
    steps = []
    endings = []
    for g in ("spread", "near"):
        first, records, _ = retrieve(bank, t, g)
        i = first["goal"]
        p = transfer(bank[i], t, g, records[i]["witness"])
        assert not t.reverse and p["steps"][-1]["op"] == "cardinality"
        edge = 0
        for step in p["steps"][:-1]:
            op = step["op"]
            steps.append((op, 1, edge) if op == "image" else (op, edge))
            edge = len(steps) + 1
        endings.append(edge)
    q = program(
        p["inputs"], *steps, ("difference", *endings), ("cardinality", len(steps) + 2)
    )
    answer = execute(w, q)
    assert answer == direct(t, "spread") - direct(t, "near")
    return dict(ops=[x["op"] for x in q["steps"]], extra=answer)


def overflow(w):
    edges = [[i, i + 1] for i in range(32)]
    relation = dict(relation=[1, 1, edges])
    a = execute(w, program([relation], ("domain", 0), ("cardinality", 1)))
    b = exchange(
        w, program([relation], ("closure", 0), ("domain", 1), ("cardinality", 2))
    )
    assert a == 32 and b == {"Err": "exhausted"}
    return [a, b]


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        print(
            json.dumps(
                dict(
                    ablations=ablate(w, blocks(1)),
                    hub=harder(w),
                    composed=compose(w),
                    overflow=overflow(w),
                ),
                indent=2,
            )
        )
        w.stdin.close()
        assert w.wait() == 0
