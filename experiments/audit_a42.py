"""Audit all alternatives using exhaustive enumeration and independent adjacency walks."""

import sys, subprocess
from collections import Counter
from a42_review import blocks, review
from a42_study import FAMILIES, misleading, cell
from analog_world import reference, paired, wake, sensitive
from a12 import BENCH
from m314_store import encode


def visit(s, g):
    seen = set()
    todo = [s.root]
    while todo:
        v = todo.pop()
        for a, b, c in s.arcs:
            if s.reverse:
                a, b = b, a
            if a != v or (g == "spread" and c < s.limit) or b in seen:
                continue
            seen.add(b)
            if g == "spread":
                todo.append(b)
    return len(seen)


def audit_library(x, bank, t, g):
    legal = []
    for j, k in enumerate(bank):
        permitted = k.goal == g and (g == "near" or k.scene.limit == t.limit)
        maps = reference(k.scene, t, g) if permitted else set()
        rec = x["records"][j]
        if maps:
            legal.append(j)
            assert tuple(map(tuple, rec["witness"])) in maps
        assert rec["matches"] == len(maps)
    assert x["valid"] == legal
    assert x["first"].get("goal") == next(iter(legal), None)
    assert x["truth"] == visit(t, g)
    assert x["outcomes"] == {
        name: x["truth"] for name, j in x["first"].items() if j in legal
    }


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if k not in ("timing", "ns")}
    if isinstance(x, list):
        return list(map(strip, x))
    return x


def check(n):
    stats = Counter()
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        for b, block in enumerate(blocks(n)):
            for j, row in enumerate(block["rows"]):
                seed = 970000 + b * 100 + j * 10
                assert row["seed"] == seed
                assert encode(strip(cell(w, b, j))) == encode(strip(row))
                s, t, u = paired(seed + j, FAMILIES[j])
                for key, z, g in (("exact", t, "whole"), ("partial", u, "spread")):
                    c = row["cases"][key]
                    assert {tuple(map(tuple, p)) for p in c["maps"]} == reference(
                        s, z, g
                    )
                    assert c["answer"] == c["truth"] == visit(z, "spread")
                audit_library(row["tricky"], misleading(seed, s, u), u, "spread")
                for m, y in enumerate(row["wake"]):
                    bank, t, g, domains = wake(seed + 5 + m, FAMILIES[j], m)
                    assert FAMILIES[j] not in domains
                    audit_library(y, bank, t, g)
                    stats["retrieved"] += bool(y["valid"])
                s, t = sensitive(seed + 4)
                for g, trial in row["trap"].items():
                    assert trial["raw"] == visit(s, g) and trial["truth"] == visit(t, g)
                    assert trial["guarded"] == (1 if g == "near" else None)
                    stats["unsafe_baseline"] += trial["raw"] != trial["truth"]
        w.stdin.close()
        assert w.wait() == 0
    assert stats["retrieved"] == review(n)["wake"]["arms"]["goal"]["correct"]
    print("96 replays, 4608 donor checks", dict(stats))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    check(int(sys.argv[1]))
