"""Read-only paired trajectory analysis."""

import json, statistics as st
import numpy as np
from b31_trial import key, path, read, guard, N, DOMAINS, REGIMES, ARMS

INFO = ("abrupt", "drift", "recurring", "volatile", "intermittent")


def windows(ms, rep=1):
    return dict(
        wall=sum(m["ns"] for m in ms) / 1e9 / rep,
        cpu=sum(m["cpu"] for m in ms) / rep,
        peak=max(m["peak"] for m in ms),
        valid=sum(bool(m["pkg"]) for m in ms),
        pkg=sum(m["pkg"] for m in ms) / rep if all(m["pkg"] for m in ms) else None,
    )


def summary(rs):
    n = len(rs) * N

    def total(k):
        return sum(r[k] for r in rs)

    shock = sum(r["shock"][0] for r in rs)
    return dict(
        n=n,
        ok=total("ok"),
        probes=total("probes"),
        immediate=total("corrected"),
        already_correct=total("unnecessary"),
        missing=total("missing"),
        revisions=total("contradictions"),
        longest_median=st.median(r["longest"] for r in rs),
        ll=[sum(r["loss"][i] for r in rs) / n for i in range(5)],
        brier=[sum(r["brier"][i] for r in rs) / n for i in range(5)],
        ece=sum(
            abs(sum(r["bins"][i][0] - r["bins"][i][1] for r in rs)) for i in range(5)
        )
        / n,
        high=total("high"),
        bad=total("bad"),
        missed=total("missed"),
        controller_ms=total("decision_ns") / 1e6,
        update_ms=total("update_ns") / 1e6,
        trail=max(r["trail_bytes"] for r in rs),
        shock_n=shock,
        shock_ok=sum(r["shock"][2] for r in rs),
        shock_q=sum(r["shock"][1] for r in rs) / shock,
        quiet_q=(total("confidence") - sum(r["shock"][1] for r in rs)) / (n - shock),
        hazard=total("hazard") / len(rs),
    )


def report(n):
    guard()
    pin = key()
    cal = read(path(n, "cal"), pin)
    bs = [read(path(n, j), pin) for j in range(16)]
    extras = [read(path(n, "extra" + str(j)), pin) for j in range(16)]
    draws = np.random.default_rng(3102).integers(16, size=(5000, 16))

    def ci(vals):
        a = np.array(vals)
        return [
            float(a.mean()),
            *np.percentile(
                a[draws].mean(axis=1), [2.5, 97.5, 100 / 120, 100 - 100 / 120]
            ).tolist(),
        ]

    def cells(b, domains=DOMAINS, regs=INFO):
        return [b["block"][d]["cells"][r]["policies"] for d in domains for r in regs]

    def paired(f, domains=DOMAINS, regs=INFO):
        return ci([st.mean(f(c) for c in cells(b, domains, regs)) for b in bs])

    def compare(a, b):
        return lambda c: (c[a]["ok"] - c[b]["ok"]) / N

    contrasts = dict(
        active=compare("adaptive", "never"),
        loss=lambda c: (c["adaptive"]["loss"][0] - c["adaptive"]["loss"][4]) / N,
        floor=compare("floor", "confidence"),
        random=compare("random5", "period5"),
        vs_period=compare("adaptive", "period5"),
    )
    result = dict(
        pin=pin,
        peak=bs[0]["peak"],
        calibration=cal,
        contrasts={k: paired(f) for k, f in contrasts.items()},
    )
    for d in DOMAINS:

        def records(p, regs=INFO):
            return [c[p] for b in bs for c in cells(b, [d], regs)]

        arms = {}
        for p in ARMS:
            abrupt = records(p, ["abrupt"])
            arms[p] = dict(
                informative=summary(records(p)),
                all=summary(records(p, REGIMES)),
                delay=[r["delay"] for r in abrupt],
                cost=windows([b["block"][d]["times"][p] for b in bs], 5),
                regimes={
                    r: [
                        sum(t["ok"] for t in records(p, [r])),
                        sum(t["probes"] for t in records(p, [r])),
                    ]
                    for r in REGIMES
                },
            )
        development = {}
        for name in extras[0]["development"][d]:
            development[name] = {}
            for condition in ("forced", "free"):
                rows = [e["development"][d][name][condition] for e in extras]
                development[name][condition] = {
                    k: sum(r[k] for r in rows)
                    for k in (
                        "ok",
                        "probes",
                        "intended",
                        "late",
                        "bad",
                        "contradictions",
                    )
                }
                development[name][condition].update(
                    confidence=sum(r["confidence"] for r in rows) / 16 / N,
                    delay=st.median(r["delay"] for r in rows),
                )
        result[d] = dict(
            arms=arms,
            dev=development,
            contrasts={k: paired(f, [d]) for k, f in contrasts.items()},
            delivery=summary(records("adaptive", ["delivery"])),
        )
    result["physical"] = {}
    for p in extras[0]["economy"]:
        samples = [e["economy"][p] for e in extras[:4]]
        result["physical"][p] = dict(
            windows([x["meter"] for x in samples]),
            ok=sum(x["data"]["ok"] for x in samples),
            probes=sum(x["data"]["probes"] for x in samples),
        )
    return result


if __name__ == "__main__":
    print(json.dumps(report(1), indent=2))
