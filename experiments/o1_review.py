"""Aggregate paired outcomes. Confirm each physical artifact from disk again."""

import json
import statistics as st
from collections import Counter

from o1_trial import (
    FAULTS,
    HOME,
    KINDS,
    LAYOUTS,
    POLICIES,
    consume,
    digest,
    key,
    raster,
    read,
    result,
    score,
    svg,
)


def review(n):
    token = key()
    blocks = [read(HOME / f"run-{n}-{i}.bin", token) for i in range(36)]
    data = [b["row"] for b in blocks if "outputs" in b["row"]]
    visual = [b["row"] for b in blocks if "trials" in b["row"]]
    assert {(x["kind"], x["k"]) for x in data} == {
        (k, v) for k in KINDS for v in [1, 1000]
    }
    assert {tuple(x["g"][:2]) for x in visual} == {
        (l, i) for l in LAYOUTS for i in range(4, 10)
    }
    rows = [y for x in data for y in x["outputs"]]
    negatives = Counter()
    for x in data:
        for y in x["outputs"]:
            blob = (HOME / y["file"]).read_bytes()
            assert (
                consume(blob, y["file"].split(".")[-1], result(x["kind"], x["k"]))
                == y["ok"]
            )
            negatives.update(y["negative"].keys())
    trials = [y for x in visual for y in x["trials"]]
    for x in visual:
        assert Counter((y["fault"], y["policy"]) for y in x["trials"]) == Counter(
            (f, p) for f in FAULTS for p in POLICIES
        )
    for y in trials:
        for a in y["steps"]:
            b = (HOME / a["file"]).read_bytes()
            assert (
                digest(b) == a["sha"]
                and b == svg(a["scene"])
                and score(y["goal"], b, raster(b)) == a["pass"]
            )

    def resources(group):
        ms = [b["meter"] for b in blocks if group in b["row"]]
        if group in POLICIES:
            ms = [x["windows"][group] for x in visual]
        return dict(
            seconds=sum(m["ns"] for m in ms) / 1e9,
            cpu=sum(m["cpu"] for m in ms),
            peak=max(m["peak"] for m in ms),
            joules=sum(m["pkg"] for m in ms) if all(m["pkg"] for m in ms) else None,
            valid_windows=sum(bool(m["pkg"]) for m in ms),
        )

    def costs(items):
        c = Counter()
        for y in items:
            c.update(y["cost"])
        return {k: round(v / 1e6, 4) for k, v in c.items()}

    def policy(group):
        a = [y["steps"] for y in group]
        return dict(
            first=sum(t[0]["pass"] for t in a),
            final=sum(t[-1]["pass"] for t in a),
            damaged=sum(t[0]["pass"] and not t[-1]["pass"] for t in a),
            changed_valid=sum(t[0]["pass"] and len(t) > 1 for t in a),
            attempts=sum(map(len, a)),
            bytes=sum(s["size"] for t in a for s in t),
            ms=costs(group),
        )

    starts = [y for y in trials if y["policy"] == "combined"]

    def detect(group):
        a = [y["steps"][0] for y in group]
        return [
            len(a),
            sum(s["pass"] for s in a),
            *[
                sum(bool(fn(s)) for s in a)
                for fn in (
                    lambda s: s["geometry"],
                    lambda s: s["pixels"],
                    lambda s: s["geometry"] or s["pixels"],
                )
            ],
        ]

    def outcomes(group):
        return {
            p: policy([y for y in group if y["policy"] == p])["final"] for p in POLICIES
        }

    out = dict(
        resources={g: resources(g) for g in ("outputs", "trials")},
        allocation=blocks[0]["warm_peak"],
        reports=dict(
            ok=sum(y["ok"] for y in rows),
            fixed=sum(y["fixed"] for y in rows),
            equal={m: sum(y["matches"][m] for y in rows) for m in rows[0]["matches"]},
            bytes=sum(y["size"] for y in rows),
            faults=negatives,
            false_accept=sum(sum(y["negative"].values()) for y in rows),
            ms=costs(data),
            median_ns={
                m: st.median(y["planning200"][m] for y in rows) / 200
                for m in rows[0]["planning200"]
            },
        ),
        language=sum(x["language"] for x in visual),
        variant_ms=costs(visual),
        variants={
            m: sum(x["variants"][m] for x in visual) for m in visual[0]["variants"]
        },
        windows={p: resources(p) for p in POLICIES},
        policies={p: policy([y for y in trials if y["policy"] == p]) for p in POLICIES},
        families={
            l: outcomes([y for y in trials if y["goal"][0] == l]) for l in LAYOUTS
        },
        detection={f: detect([y for y in starts if y["fault"] == f]) for f in FAULTS},
        faults={f: outcomes([y for y in trials if y["fault"] == f]) for f in FAULTS},
    )
    print(json.dumps(out, indent=2))
