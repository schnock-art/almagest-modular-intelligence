# SPDX-License-Identifier: MPL-2.0
"""Development selection and block-level accounting, never used by route providers."""

from collections import Counter
import numpy as np
from xc_choice import PROVIDERS, SIMPLE


def outcome(m, p):
    if p == "oracle":
        return int(any(x[0] for x in m["results"].values()))
    return int(m["results"].get(m["selected"][p], [0])[0])


def calibration(rows):
    def best(options):
        return max(
            options,
            key=lambda k: sum(outcome(m, k) for row in rows for m in row["matrix"]),
        )

    prediction = {}
    for kind in rows[0]["work"]:
        total = Counter()
        for row in rows:
            for job in row["work"][kind]["fresh"][0]:
                total.update(job[3])
        prediction[kind] = max(total, key=total.get)
    return dict(fixed=best(PROVIDERS), simple=best(SIMPLE), prediction=prediction)


def aggregate(rows, dev):
    bootstrap = np.random.default_rng(11551).integers(0, len(rows), (10000, len(rows)))
    totals = Counter()
    vectors = []
    for row in rows:
        c = Counter()
        for name, w in row["evidence"].items():
            t = w["t"]
            y = w["world"][t]
            blind = y != t
            diagnostic = blind and w["detectable"]
            c["blind"] += blind
            c["diagnostic"] += diagnostic
            for mode, r in w["trials"].items():
                a = r["answer"]
                ok = a == y
                bad = a is not None and not ok
                for k, val in dict(
                    ok=ok,
                    bad=bad,
                    refuse=a is None,
                    tests=len(r["events"]),
                    ns=r["ns"],
                    detect=r["detected"] and w["detectable"],
                    false_alarm=r["detected"] and not w["detectable"],
                    brier=(r["confidence"] - int(ok)) ** 2 if a is not None else 0,
                ).items():
                    c[mode + "." + k] += val
                if mode == "adequacy":
                    c["diagnostic_bad"] += diagnostic and bad
                    c["recovered"] += diagnostic and ok
                    c["false"] += name == "unfamiliar" and not ok
                    c[name + "_correct"] += ok
                    c[name + "_refused"] += a is None
                if mode == "ordinary":
                    c["blind_bad"] += blind and bad
            c["detectable"] += w["detectable"]
        for mode, kind, y, a, call, trace in row["twins"]:
            c[mode + "_calls"] += call
            c[mode + "_unnecessary"] += call and kind == "redundant"
            c[mode + "_service"] += a == y
            if kind == "peer":
                c[mode + "_peer"] += a == y
            if kind == "sealed" and mode == "directed":
                c["forced"] += (a or 0) == y
        for k, (y, check, pair, a) in zip(("shared", "independent"), row["groups"]):
            c[k + "_wrong"] += a is not None and a != y
            c[k + "_ok"] += a == y
        for m in row["matrix"]:
            c["selection_ns"] += m["search_ns"]
            for p in (*m["selected"], "oracle"):
                c["service_" + p] += outcome(m, p)
            for p, k in m["selected"].items():
                if k:
                    result = m["results"][k]
                    c["price_" + p] += m["menu"][k]["price"]
                    c["wrong_" + p] += result[1] == "delivered" and not result[0]
                    c["time_" + p] += result[2]
                    c["attempt_" + p] += 1
            c["multiple"] += len(m["results"]) >= 2
            c["three"] += len(m["results"]) == 3
        for kind, work in row["work"].items():
            for mode, (jobs, cost) in work.items():
                for prefix in (kind + "_", "mix_"):
                    k = prefix + mode
                    for metric, v in zip(("wall", "cpu", "joules"), cost):
                        if v is not None:
                            c[k + "_" + metric] += v
                        elif metric == "joules":
                            c[k + "_missing"] += 1
                    c[k + "_ok"] += sum(j[0] for j in jobs)
                    c[k + "_sent"] += sum(j[1] == "delivered" for j in jobs)
                    c[k + "_questions"] += sum(j[4] for j in jobs)
                for i, j in enumerate(jobs):
                    s = j[3]
                    if kind == "repeat":
                        c[mode + "_through_" + str(i)] += sum(
                            x[2] for x in jobs[: i + 1]
                        )
                    if mode == "fresh":
                        for stage, v in s.items():
                            c[kind + "_stage_" + stage] += v
                        top = max(s, key=s.get)
                        if 2 * s[top] > sum(s.values()):
                            c["clear"] += 1
                            c["identified"] += top == dev["prediction"][kind]
                            c["clear_" + top] += 1
            predicted = kind == "repeat"
            baseline = work["fresh"][1][0]
            c[kind + "_recommend"] += predicted
            c[kind + "_useful"] += predicted and work["adaptive"][1][0] < baseline
        totals.update(c)
        vectors.append(c)
    ref = min(("fresh", "retain"), key=lambda k: totals["mix_" + k + "_wall"])
    report = {}

    def record(label, n, d=1, primary=False):
        def value(c, k):
            return k(c) if callable(k) else c[k] if isinstance(k, str) else k

        a, b = np.array([[value(c, k) for k in (n, d)] for c in vectors], float).T
        da, db = a[bootstrap].sum(1), b[bootstrap].sum(1)
        q = 0.025 / (3 if primary else 1)
        report[label] = [
            float(a.sum()),
            float(b.sum()),
            *[
                round(float(v), 6)
                for v in (
                    a.sum() / b.sum(),
                    *np.quantile(da[db > 0] / db[db > 0], [q, 1 - q]),
                )
            ],
        ]

    record("F01", "blind_bad", "blind")
    record("F02", lambda c: c["diagnostic"] - c["diagnostic_bad"], "diagnostic", True)
    record("F03", "false")
    record("F04", "forced", 2)
    record("F05", "recovered", "diagnostic")
    for f, k in [("F06", "fixed"), ("F07", "simple")]:
        record(
            f,
            lambda c: c["service_integrated"] - c["service_" + dev[k]],
            8,
            k == "fixed",
        )
    for f, k, a, b in [
        ("F08", "mix_", ref, "adaptive"),
        ("F10", "repeat_", "fresh", "retain"),
    ]:
        record(
            f,
            lambda c: c[k + a + "_wall"] - c[k + b + "_wall"],
            k + a + "_wall",
            f == "F08",
        )
    record("F09", "identified", "clear")
    record("F11", lambda c: c["directed_peer"] - c["local_peer"], 2)
    record("F12", lambda c: c["shared_wrong"] - c["independent_wrong"])
    return dict(development=dev, fastest=ref, forecast=report, totals=totals)
