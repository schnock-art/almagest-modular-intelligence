# SPDX-License-Identifier: MPL-2.0
"""Read-only economic analysis of private B2 run 1. Public output is aggregate."""

from collections import Counter, defaultdict
import json, re, statistics
import numpy as np
from b2_store import Store
from b2_quality import spots, data, cross, normal
from b2_words import extended


def meter(rows):
    r = list(rows)

    def total(field):
        return (
            sum(x[field] for x in r)
            if all(x.get(field) is not None for x in r)
            else None
        )

    gpu = [(x["samples"][0][2], x["samples"][-1][2]) for x in r]
    util = [p[4] for x in r for p in x["samples"] if p[4] is not None]
    return dict(
        calls=len(r),
        ns=total("ns"),
        cpu_s=total("cpu"),
        package_j=total("pkg"),
        device_j=sum(b - a for a, b in gpu) / 1000
        if all(a is not None and b is not None and b >= a for a, b in gpu)
        else None,
        prompt=total("prompt_eval_count"),
        tokens=total("eval_count"),
        peak_bytes=max(x["peak"] for x in r),
        mean_gpu=statistics.mean(util) if util else None,
        length=sum(x["done_reason"] == "length" for x in r),
    )


def ci(x):
    return np.nanpercentile(x, [2.5, 97.5]).tolist()


def comparison(x):
    a = defaultdict(list)
    for r in x:
        a[r["i"]].append((1 if r["solver"] == r["author"] else -1) * r["ok"])
    deltas = [sum(l) / 2 for l in a.values()]
    return dict(
        groups=len(a),
        correct={
            s + "_" + m: sum(
                r["ok"] for r in x if r["solver"] == s and r["author"] == m
            )
            for s in ["small", "large"]
            for m in ["small", "large"]
        },
        rule=sum(r["rule"] for r in x) // 2,
        delta=statistics.mean(deltas),
        interval=ci(
            np.random.default_rng(552).choice(deltas, (2000, len(deltas))).mean(1)
        ),
    )


def language(s):
    with s.transaction():
        rows = data(s)
        base = cross(s, rows, True)
        extra = cross(s, extended(rows), True)
    accepted = {
        0,
        1,
        2,
        5,
        6,
        7,
        9,
        10,
        12,
        13,
        14,
        15,
        16,
        17,
        18,
        19,
        20,
        21,
        22,
        23,
        24,
        25,
        28,
        31,
    }
    audit = Counter(
        ("yes" if r["ok"] else "no")
        + ("_clear" if j in accepted else "_disputed" if j in (8, 30) else "_fail")
        for j, r in enumerate(spots(rows))
    )
    free = [r for r in rows if r["style"] == "free"]
    rows = [r for r in rows if r["style"] != "free"]
    groups = np.zeros((100, 10))
    seen = set()
    by = defaultdict(Counter)
    shapes = set()
    for r in rows:
        t, m, k, i = r["t"], r["m"], r["k"], r["i"]
        g = groups[i - 1000]
        c = by[m + str(k)]
        c["slots"] += 1
        c["parsed"] += int(bool(t))
        if r["j"] == 0:
            g[4 if k == 1 else 5] += r["r"]["ns"] / 1e9
        if not r["ok"]:
            continue
        c["accepted"] += 1
        g[0 if m == "small" else 1] += 1
        token = (i, normal(t))
        shapes.add(re.sub("[0-9]+", "N", token[1]))
        if token not in seen:
            g[2] += 1
        if (k, token) not in seen:
            g[6 if k == 1 else 7] += 1
        if (m, k, token) not in seen:
            c["unique"] += 1
        seen.update((token, (k, token), (m, k, token)))

    def calc(g):
        a, b, u, _, s, t, v, w, _, _ = g.T
        return np.array(
            [(a + b) / 1000, 1 - u / (a + b), (b - a) / 500, w * s / (t * v) - 1]
        )

    rng = np.random.default_rng(552)
    idx = rng.integers(0, 100, (2000, 100))
    draws = calc(groups[idx].sum(1))
    sizes = np.array(
        [[r["size"] for r in rows if r["i"] == i] for i in range(1000, 1100)]
    )
    calls = {
        m + str(k): meter(
            r["r"] for r in rows if r["m"] == m and r["k"] == k and not r["j"]
        )
        for m in ("small", "large")
        for k in (1, 4)
    }
    return dict(
        calls=calls,
        slots=by,
        totals=groups.sum(0).tolist(),
        templates=len(shapes),
        size=[float(np.median(sizes)), ci(np.median(sizes[idx], axis=(1, 2)))],
        forecast={
            f"F0{j + 6}": [v, ci(draws[j])] for j, v in enumerate(calc(groups.sum(0)))
        },
        strict=comparison(base),
        sensitivity=comparison(extra),
        audit=audit,
        free=dict(
            n=len(free),
            parsed=sum(bool(r["t"]) for r in free),
            accepted=sum(r["ok"] for r in free),
        ),
        verification_ns=sum(r["ns"] for r in rows),
    )


def report():
    out = {}
    for scope in ("calibration", "regression"):
        s = Store(scope=scope)
        if scope == "calibration":
            out["language"] = language(s)
        with s.transaction():
            rows = defaultdict(list)
            for (i,) in s.db.execute(
                "select id from nodes where scope=? and kind='raw'", (scope,)
            ):
                d = s.read(i)
                r = d["request"]
                rows["author" if r["temperature"] else r["model"]].append(d["value"])
            out[scope] = {m: meter(v) for m, v in rows.items()}
        if scope == "regression":
            econ = json.loads((s.path / "economic.json").read_bytes())
            for r in econ["replay"]:
                assert r["signature"] == econ["fresh"]["signature"]
            assert econ["selective"]["signature"] == econ["full"]["signature"]
            for r in [*econ["replay"], *(v for k, v in econ.items() if k != "replay")]:
                r.pop("signature", None)
            out["trial"] = econ
        s.close()
    return out


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
