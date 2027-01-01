# SPDX-License-Identifier: MPL-2.0
"""Offline scoring of model outputs by ordered prefix/suffix oracle."""

from time import perf_counter_ns as now
import numpy as np
import l5_data as old
from l5_model import infer
from l5_audit import answer
from rose_history import check
from rose_models import predict, split
from rose_panel import OMIT


def pair(w, q, docs, arm):
    if arm == "direct":
        return [infer(w, q, d, True)[1] for d in docs]
    return [predict(w, q, d, arm) for d in docs]


def regression(records, models):
    out = []
    for r in records:
        q, d = r["q"], r["doc"]
        docs = [d, old.reflect(d)]
        t = now()
        typed = pair(models["typed"], q, docs, "typed")
        check(
            all(
                old.execute(idx, obs, q) == answer(obs["objects"], idx)
                for idx, obs in zip(typed, docs)
            ),
            "retrospective solver",
        )
        direct = pair(models["direct"], q, docs, "direct")
        typo = predict(models["typed"], old.typo(q), d, "typed")
        out.append(
            dict(key=r["key"], typed=typed, direct=direct, typo=typo, ns=now() - t)
        )
    return out


def examine(records, models):
    out = []
    for j, r in enumerate(records):
        q, d = r["q"], r["doc"]
        docs = [d, old.reflect(d)]
        row = dict(key=r["key"])
        for a in (
            "standard",
            "comprehensive",
            "full",
            "short",
            "repeat",
            "aug",
            "flat",
            "slots",
            "cross",
            "bins",
        ):
            t = now()
            row[a] = pair(models[a], q, docs, a)
            row[a + "_ns"] = now() - t
        for a in ("standard", "comprehensive", "full"):
            row[a + "_known"] = predict(models[a], r["familiar"], d, a)
        for a in ("full", "aug"):
            row[a + "_noise"] = predict(models[a], r["noise"], d, a)
        for a in ("small", "wide") if (j // 2) % 2 else ("wide", "small"):
            idx, _, times = infer(models[a], q, d)
            row[a] = idx
            row[a + "_time"] = times
        t = now()
        row["answers"] = [old.execute(i, obs, q) for i, obs in zip(row["full"], docs)]
        row["execution_ns"] = now() - t
        out.append(row)
    return out


def ratio(x, y):
    return None if not y else 100 * x / y


def paired(records, preds):
    for r, p in zip(records, preds, strict=True):
        check(r["key"] == p["key"], "pairing")
        obs = r["doc"]["objects"]
        yield r, p, [answer(obs, r["i"], rev) for rev in (False, True)]


def retro_report(records, runs):
    out = {}
    for part in ["fresh", "held"]:
        for arm, runs_a in runs.items():
            data = [
                (r["i"], p, y)
                for run in runs_a
                for r, p, y in paired(records, run)
                if r["key"].split("/")[2] == part
            ]
            values = [
                [
                    p["typed"][0] == i,
                    p["typed"] == [i, i],
                    p["direct"] == y,
                    p["typo"] == i,
                    *[a != b for a, b in zip(split(i), split(p["typed"][0]))],
                ]
                for i, p, y in data
            ]
            out[arm + "_" + part] = dict(
                n=len(data),
                exact=sum(v[0] for v in values),
                seed_exact=[
                    sum(
                        p["typed"][0] == r["i"]
                        for r, p, _ in paired(records, run)
                        if r["key"].split("/")[2] == part
                    )
                    for run in runs_a
                ],
                rates=(100 * np.mean(values, axis=0)).tolist(),
                median_pair_ms=float(np.median([p["ns"] for _, p, _ in data])) / 1e6,
            )
    return out


def timing(samples):
    ms = np.asarray(samples) / 1e6
    return dict(
        median_ms=float(np.median(ms)),
        p95_ms=float(np.percentile(ms, 95)),
        per_second=1000 / float(ms.mean()),
    )


def report(records, runs, selected, support):
    grouped = {}
    lat = {"small": [], "wide": []}
    arms = {}
    extra = {}
    for s, run in enumerate(runs):
        for r, p, y in paired(records, run):
            i = r["i"]
            n = len(r["doc"]["objects"])
            actual = [
                answer(r["doc"]["objects"], idx, bool(j))
                for j, idx in enumerate(p["full"])
            ]
            check(p["answers"] == actual, "solver disagreement")
            matched = all(a in support for a in y)
            for a in [
                "full",
                "aug",
                "short",
                "repeat",
                "slots",
                "flat",
                "standard",
                "comprehensive",
                "cross",
                "bins",
            ]:
                direct = a in ("bins", "cross")
                pred = p[a]
                service = pred == y if direct else pred == [i, i]
                correct = (
                    pred[0] == y[0]
                    if direct
                    else answer(r["doc"]["objects"], pred[0]) == y[0]
                )
                arms.setdefault(f"{a}_{n}", []).append([correct, service])
                if i < 8:
                    extra.setdefault(
                        f"{a}_" + ("supported" if matched else "extrapolation"), []
                    ).append(service)
            clean = int(p["full"][0] == i)
            features = dict(
                known=int(p["full_known"] == i),
                novel=clean,
                standard_known=int(p["standard_known"] == i),
                comprehensive_known=int(p["comprehensive_known"] == i),
            )
            for route in ("standard", "comprehensive"):
                features[route + "_novel"] = int(p[route][0] == i)
            if n == 8:
                for a in lat:
                    lat[a].append(sum(p[a + "_time"]))
                features.update(
                    F02=int(p["comprehensive"][0] == i),
                    F03=(p["comprehensive"][0] == i) - (p["standard"][0] == i),
                    F04=(p["aug_noise"] == i) - (p["full_noise"] == i),
                    F05=clean - (p["aug"][0] == i),
                    volume=clean - (p["short"][0] == i),
                    diversity=clean - (p["repeat"][0] == i),
                )
                if i < 8 and matched:
                    features["F09"] = (p["full"] == [i, i] and actual == y) - (
                        p[selected] == y
                    )
                if i in OMIT:
                    features["F10"] = (p["slots"][0] == i) - (p["flat"][0] == i)
            cell = grouped.setdefault((s, r["f"], r["b"]), {})
            for k, v in features.items():
                name = k + str(n) if k.endswith(("known", "novel")) else k
                cell.setdefault(name, []).append(v)
    for cell in grouped.values():
        a, b, c, d = [
            np.array(cell[k]) for k in ("known8", "novel8", "known16", "novel16")
        ]
        cell.update(
            grammar=(b - a + d - c) / 2,
            size=(c - a + d - b) / 2,
            interaction=d - c - b + a,
        )
    nf = max(r["f"] for r in records) + 1
    nb = max(r["b"] for r in records) + 1
    rng = np.random.default_rng(33)
    si = rng.integers(len(runs), size=(2000, len(runs), 1, 1))
    fi = rng.integers(nf, size=(2000, 1, nf, 1))
    bi = rng.integers(nb, size=(2000, 1, nf, nb))
    results = {}
    for key in sorted(set.union(*(set(x) for x in grouped.values()))):
        x = np.zeros((len(runs), nf, nb, 2))
        for loc, c in grouped.items():
            vs = c.get(key, [])
            x[loc] = [sum(vs), len(vs)]
        draws = x[si, fi, bi].sum(axis=(1, 2, 3))
        draws = draws[draws[:, 1] > 0]

        def marginal(axis):
            totals = x.sum(axis=axis)
            return [ratio(float(a), int(b)) for a, b in totals]

        results[key] = dict(
            value=ratio(float(x[..., 0].sum()), int(x[..., 1].sum())),
            n=int(x[..., 1].sum()),
            ci=np.percentile(100 * draws[:, 0] / draws[:, 1], [2.5, 97.5]).tolist(),
            family=marginal((0, 2)),
            seed=marginal((1, 2)),
        )
    times = {k: timing(v) for k, v in lat.items()}
    for arm in lat:
        for j, stage in enumerate(("features", "multiply", "decode")):
            times[arm + "_" + stage] = timing(
                [
                    p[arm + "_time"][j]
                    for run in runs
                    for r, p in zip(records, run)
                    if len(r["doc"]["objects"]) == 8
                ]
            )
    for k in runs[0][0]:
        if k.endswith("_ns"):
            times[k] = timing([p[k] for run in runs for p in run])
    return dict(
        effects=results,
        latency=times,
        F12=times["wide"]["median_ms"] / times["small"]["median_ms"],
        arms={k: (100 * np.mean(v, axis=0)).tolist() for k, v in arms.items()},
        counts={k: [sum(v), len(v)] for k, v in extra.items()},
    )
