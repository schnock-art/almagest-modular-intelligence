"""Aggregate run records by matched block. No fitting or policy changes."""

import json, math
from statistics import mean
from collections import Counter
import numpy as np
from env_trial import DOMAINS, ARMS, TIMES, pin, path, read, guard

SHIFT = ("offset", "gain", "both")


def metrics(rows):
    chosen = [r for r in rows if r["result"]["accepted"]]
    pairs = [(r["decision"]["confidence"], int(r["result"]["ok"])) for r in chosen]
    n = len(chosen)
    ok = sum(y for q, y in pairs)
    ece = sum(
        abs(sum(q - y for q, y in pairs if min(4, int(5 * q)) == i)) for i in range(5)
    )
    ds = [r["decision"] for r in rows]
    return dict(
        n=len(rows),
        accepted=n,
        ok=ok,
        errors=n - ok,
        high=sum(q >= 0.8 for q, y in pairs),
        high_errors=sum(q >= 0.8 and not y for q, y in pairs),
        brier=mean((q - y) ** 2 for q, y in pairs) if n else None,
        log_loss=mean(
            -math.log(max(1e-6, min(1 - 1e-6, q if y else 1 - q))) for q, y in pairs
        )
        if n
        else None,
        ece=ece / n if n else None,
        probes=sum(len(d["tests"]) for d in ds),
        tests=dict(Counter(p["test"] for d in ds for p in d["tests"])),
        bits=sum(d["information"] for d in ds),
        sufficient_ambiguous=sum(
            len(d["compatible"]) > 1 and d["confidence"] > 0.999999 for d in ds
        ),
        controller_ms=sum(d["controller_ns"] for d in ds) / 1e6,
        probe_ms=sum(d["probe_ns"] for d in ds) / 1e6,
    )


def cost(groups, rep):
    meters = [r["meter"] for r in groups]
    return dict(
        seconds=sum(m["ns"] for m in meters) / 1e9 / rep,
        cpu=sum(m["cpu"] for m in meters) / rep,
        peak=max(m["peak"] for m in meters),
        valid=sum(bool(m["pkg"]) for m in meters),
        joules=sum(m["pkg"] for m in meters) / rep
        if all(m["pkg"] for m in meters)
        else None,
    )


def memory(groups, rep):
    seq = [a["data"] for a in groups]
    allrows = sum(seq, [])
    delay = [next((j for j, r in enumerate(s[4:8]) if r["ok"]), 4) for s in seq]
    return dict(
        cost=cost(groups, rep),
        ok=sum(r["ok"] for r in allrows),
        n=len(allrows),
        delay=dict(Counter(delay)),
        abrupt_errors=sum(not r["ok"] for s in seq for r in s[4:8]),
        stable_repeat=sum(r["probes"] for s in seq for r in s[1:4]),
        reused=sum(r["reused"] for r in allrows),
        total_probes=sum(r["probes"] for r in allrows),
        return_probes=sum(r["probes"] for s in seq for r in s[8:11]),
        return_ms=sum(
            r["sentinel_ns"] + r["probe_ns"] + r["cache_ns"]
            for s in seq
            for r in s[8:11]
        )
        / 1e6,
        return_ok=sum(r["ok"] for s in seq for r in s[8:11]),
        cache_ms=sum(r["cache_ns"] for r in allrows) / 1e6,
        bytes_max=max(r["state_bytes"] for r in allrows),
    )


def review(n):
    guard()
    token = pin()
    bundles = [read(path(n, i), token) for i in range(32)]
    hist = read(path(n, "history"), token)
    out = dict(
        pin=token,
        prior=hist["data"]["prior"],
        calibration=cost([hist], 1),
        peak=bundles[0]["peak"],
    )
    draws = np.random.default_rng(311).integers(32, size=(5000, 32))

    def ci(xs):
        v = np.asarray(xs)
        return [
            float(v.mean()),
            *np.percentile(
                v[draws].mean(axis=1), [2.5, 97.5, 100 / 120, 100 - 100 / 120]
            ).tolist(),
        ]

    pooled = []
    for domain in DOMAINS:
        blocks = [d[domain] for d in bundles]
        rep = 20 if domain == "measure" else 1

        def shifts(b, p):
            return metrics([r for r in b["arms"][p]["data"] if r["label"] in SHIFT])

        def gain(b):
            return (shifts(b, "single")["ok"] - shifts(b, "random")["ok"]) / 6

        pooled.append([gain(b) for b in blocks])
        summaries = {}
        for p in ARMS:
            groups = [b["arms"][p] for b in blocks]
            rows = sum([a["data"] for a in groups], [])

            def subset(labels):
                return metrics([r for r in rows if r["label"] in labels])

            summaries[p] = dict(
                cost=cost(groups, rep),
                all=metrics(rows),
                shift=subset(SHIFT),
                cases={l: subset([l]) for l in sorted({r["label"] for r in rows})},
                kinds={
                    k: metrics(
                        [r for r in rows if r["label"] in SHIFT and r["t"]["kind"] == k]
                    )
                    for k in ("absolute", "relative")
                },
            )
        development = {}
        for name in ("stable", "volatile", "restore"):

            def stats(lo, hi):
                rows = [r for b in blocks for r in b["development"][name][lo:hi]]
                return dict(
                    n=len(rows),
                    confidence=mean(r[0] for r in rows),
                    probes=sum(r[1] for r in rows),
                    ok=sum(r[2] for r in rows),
                )

            development[name] = [stats(0, 12), stats(0, 4), stats(8, 12)]
        out[domain] = dict(
            arms=summaries,
            memory={p: memory([b["memory"][p] for b in blocks], rep) for p in TIMES},
            development=development,
            brier_gain=ci(
                [
                    shifts(b, "passive")["brier"] - shifts(b, "active")["brier"]
                    for b in blocks
                ]
            ),
            single_gain=ci(pooled[-1]),
            high_failure_reduction=ci(
                [
                    (
                        shifts(b, "passive")["high_errors"]
                        - shifts(b, "active")["high_errors"]
                    )
                    / 6
                    for b in blocks
                ]
            ),
        )
    out["paired_gain"] = ci(np.mean(pooled, axis=0))
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    review(1)
