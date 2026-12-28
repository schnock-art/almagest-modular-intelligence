"""Paired statistics on frozen predictions. No fitting on evaluation labels."""

import json, statistics as st
from collections import Counter
import numpy as np
from j_trial import guard, key, path, read, digest, encode, calibrate, panel
from j_policy import scores, HISTORIES


def metrics(rows, name):
    q = np.array([r["forecast"]["scores"][name] for r in rows])
    y = np.array([r["outcomes"][0]["valid"] for r in rows], int)
    bins = np.minimum(4, (5 * q).astype(int))
    curve = []
    for j in range(5):
        mask = bins == j
        if mask.any():
            curve.append(
                [j, int(mask.sum()), float(q[mask].mean()), float(y[mask].mean())]
            )
    a, b = q[y == 1], q[y == 0]
    auc = (
        float(((a[:, None] > b) + 0.5 * (a[:, None] == b)).mean())
        if len(a) * len(b)
        else None
    )
    top = sorted(range(len(q)), key=lambda i: (-q[i], rows[i]["goal"]["seed"]))[
        : len(q) // 4
    ]
    return dict(
        n=len(q),
        positive=int(y.sum()),
        brier=float(np.mean((q - y) ** 2)),
        loss=float(-np.log(np.clip(np.where(y, q, 1 - q), 1e-6, 1 - 1e-6)).mean()),
        auc=auc,
        ece=sum(k * abs(p - v) for _, k, p, v in curve) / len(q),
        curve=curve,
        accepted=int(sum(q >= 0.8)),
        false_accept=int(sum((q >= 0.8) & (y == 0))),
        missed=int(sum((q < 0.8) & (y == 1))),
        top_errors=int(sum(y[top] == 0)),
    )


def hit(r, p):
    return int(r["outcomes"][r["forecast"]["choices"][p]]["valid"])


def summary(rows):
    return dict(
        n=len(rows),
        selection={
            p: sum(hit(r, p) for r in rows) for p in rows[0]["forecast"]["choices"]
        },
        oracle=sum(any(v["valid"] for v in r["outcomes"][:8]) for r in rows),
        history={
            h: dict(
                mean=st.mean(r["forecast"]["history"][h][0] for r in rows),
                changed=sum(
                    r["forecast"]["history"][h][0]
                    != r["forecast"]["history"]["empty"][0]
                    for r in rows
                ),
                wins=sum(
                    r["outcomes"][r["forecast"]["history"][h][1]]["valid"] for r in rows
                ),
            )
            for h in HISTORIES
        },
        metrics={m: metrics(rows, m) for m in rows[0]["forecast"]["scores"]},
    )


def resources(items):
    ms = [r["meter"] for r in items]
    return dict(
        wall=sum(m["ns"] for m in ms) / 1e9,
        cpu=sum(m["cpu"] for m in ms),
        peak=max(m["peak"] for m in ms),
        pkg=sum(m["pkg"] for m in ms) if all(m["pkg"] for m in ms) else None,
    )


def operations(blocks, labels, p):
    items = [b["ops"][l][p] for b in blocks for l in labels]
    rows = [r for x in items for r in x["data"]]
    return dict(
        resources(items),
        wins=sum(r["result"]["observation"]["valid"] for r in rows),
        n=len(rows),
        median=st.median(r["decision"]["n"] for r in rows),
        controller_ms=sum(r["decision"]["controller_ns"] for r in rows) / 1e6,
        simulations=sum(r["decision"]["simulations"] for r in rows),
        counts=dict(Counter(r["decision"]["n"] for r in rows)),
    )


def review(n):
    guard()
    pin = key()
    cp = read(path(n, "cal"), pin)
    models = cp["fit"]["data"]
    if calibrate(cp["cal"]["data"]) != models:
        raise ValueError("calibration restoration")
    blocks = [read(path(n, i), pin) for i in range(32)]
    groups = [b["rows"]["data"] for b in blocks]
    for j, b in enumerate(blocks):
        if b["model"] != digest(encode(models)) or [
            r["goal"] for r in groups[j]
        ] != panel("test", j):
            raise ValueError("panel")
        for r in groups[j]:
            f = r["forecast"]
            if (
                r["stamp"] != digest(encode(f))
                or scores(models, f["predictions"][0]) != f["scores"]
            ):
                raise ValueError("forecast")
        for l, arms in b["ops"].items():
            for p, a in arms.items():
                for r, t in zip(
                    [
                        r
                        for r in groups[j]
                        if (r["goal"]["design"] == "plain") == (l == "familiar")
                    ],
                    a["data"],
                    strict=True,
                ):
                    i = t["decision"]["index"]
                    if (
                        i != r["forecast"]["choices"][p]
                        or t["result"]["observation"] != r["outcomes"][i]
                        or t["result"]["sha"] != r["forecast"]["predictions"][i]["sha"]
                    ):
                        raise ValueError("delivery")
    rows = sum(groups, [])
    subsets = {
        "all": lambda r: True,
        "familiar": lambda r: r["goal"]["design"] == "plain",
        "complex": lambda r: r["goal"]["design"] in ("vine", "knot"),
        "seen": lambda r: r["goal"]["condition"] != "shift",
    }
    for name in ("native", "small", "shift"):
        subsets[name] = lambda r, k=name: r["goal"]["condition"] == k
    draws = np.random.default_rng(31415).integers(32, size=(5000, 32))

    def interval(vals):
        a = np.array(vals)
        boot = a[draws].mean(axis=1)
        return [
            float(a.mean()),
            *np.percentile(boot, [2.5, 97.5, 100 / 120, 100 - 100 / 120]).tolist(),
        ]

    cis = {}
    subsets_out = {}
    for k, fn in subsets.items():
        sub = [[r for r in group if fn(r)] for group in groups]
        subsets_out[k] = summary(sum(sub, []))

        def loss(r, m):
            return (r["forecast"]["scores"][m] - r["outcomes"][0]["valid"]) ** 2

        contrasts = {
            "base_gain": lambda r: loss(r, "base") - loss(r, "broad"),
            "experience_gain": lambda r: loss(r, "empty") - loss(r, "broad"),
            "brier": lambda r: loss(r, "broad"),
            "allocation": lambda r: hit(r, "adaptive") - hit(r, "combined"),
            "simulation": lambda r: hit(r, "combined") - hit(r, "frozen"),
            "frozen": lambda r: hit(r, "frozen"),
            "combined": lambda r: hit(r, "combined"),
            "adaptive": lambda r: hit(r, "adaptive"),
        }
        cis[k] = {
            name: interval([st.mean(f(r) for r in group) for group in sub])
            for name, f in contrasts.items()
        }
    out = dict(
        pin=pin,
        panels=subsets_out,
        intervals=cis,
        disturbances=dict(Counter(r["outcomes"][0]["disturbance"] for r in rows)),
        costs={
            label: {
                p: operations(blocks, labels, p)
                for p in ("frozen", "combined", "adaptive")
            }
            for label, labels in [
                ("all", ["rich", "familiar"]),
                ("familiar", ["familiar"]),
                ("rich", ["rich"]),
            ]
        },
        allocation_peak=cp["peak"],
        calibration=resources([cp["cal"]]),
        fit=resources([cp["fit"]]),
        shadow=resources([b["rows"] for b in blocks]),
    )
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    review(1)
