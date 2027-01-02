# SPDX-License-Identifier: MPL-2.0
import numpy as np
from collections import Counter
from i6_audit import require
from i66_search import SINGLE, PORT

LIMITS = {"F01": 5, "F04": 3, "F05": 15, "F06": 10, "F08": 5, "F09": 25, "F11": 5}
GATES = {"F05": "Q05", "F09": "Q09", "F12": "Q12"}


def measures(a):
    def diff(left, right, suffix=""):
        return (a[left + suffix] - a[right + suffix], 1)

    def saving(left, right, suffix):
        return (a[right + suffix] - a[left + suffix], a[right + suffix])

    return dict(
        F01=diff("direct.split.ok", "rank.first"),
        F02=diff("rank.shuffle", "rank.first"),
        F03=(a["p3.single"], 1),
        F04=diff("mixed.adaptive", "mixed.split", ".ok"),
        F05=saving("stop.goal", "stop.unique", ".calls"),
        Q05=diff("stop.goal", "stop.unique", ".service"),
        F06=diff("stable.16.rich", "stable.16.none", ".service"),
        F07=diff("stable.16.rich", "stable.16.persistent", ".service"),
        F08=diff("return.16.rich", "return.16.conclusion", ".service"),
        F09=saving("stable.16.dependency", "stable.16.archive", ".bytes"),
        Q09=diff("stable.16.dependency", "stable.16.archive", ".service"),
        F10=(a["return.16.rich.correct"], a["return.16.rich.eligible"]),
        F11=diff("blind.complement", "blind.shared"),
        F12=saving("mixed.adaptive", "mixed.split", ".ns"),
        Q12=diff("mixed.adaptive", "mixed.split", ".ok"),
    )


def validate(a):
    require(a["blind.shared.errors"] == a["blind.complement.errors"] == 64)
    require(a["p3.single"] <= a["p3.hit"])
    for m in SINGLE + PORT:
        for mode in ("mixed", "limited"):
            k = mode + "." + m
            require(0 <= a[k + ".ok"] <= a[k + ".hit"] <= 1)
            require(a[k + ".ns"] > 0)
            if mode == "limited":
                require(a[k + ".work"] <= 30000)
    require(a["stable.16.none.bytes"] == 0)
    require(a["stable.16.rich.bytes"] <= 15 * 1024)
    require(a["return.16.rich.correct"] <= a["return.16.rich.eligible"])
    require(a["stable.16.pooled.service"] == a["stable.16.archive.service"])


def reduce_panel(stream, smoke):
    sums = Counter()
    strata = {}
    clusters = []
    for rows in stream:
        require(len(rows) == 4)
        group = []
        for a in rows:
            validate(a)
            sums.update(a)
            sub = strata.setdefault(a["order"], Counter())
            sub.update({k: v for k, v in a.items() if k.startswith("mixed.")})
            sub["cases"] += 1
            values = measures(a)
            group.append(list(values.values()))
        clusters.append(np.sum(group, axis=0))
    matrix = np.array(clusters, dtype=float)
    totals = matrix.sum(axis=0)
    rng = np.random.default_rng(390039)
    if not smoke:
        draws = []
        for _ in range(100):
            ids = rng.integers(len(matrix), size=(200, len(matrix)))
            # Multiplicities keep memory bounded for Extended.
            weights = np.stack([np.bincount(i, minlength=len(matrix)) for i in ids])
            draws.append(weights @ matrix.reshape(len(matrix), -1))
        samples = np.vstack(draws).reshape(-1, len(totals), 2)
    estimates = {}
    for i, k in enumerate(values):
        n, b = totals[i]
        value = 100 * n / b if b else None
        interval = None
        if not smoke and b and np.all(samples[:, i, 1] > 0):
            alpha = 0.025 / 15
            interval = np.quantile(
                100 * samples[:, i, 0] / samples[:, i, 1], [alpha, 1 - alpha]
            ).tolist()
        estimates[k] = dict(value=value, interval=interval, denominator=int(b))
    for k, gate in GATES.items():
        q = estimates[gate]
        if (
            q["value"] is None
            or q["value"] < -2
            or not smoke
            and (not q["interval"] or q["interval"][0] < -2)
        ):
            estimates[k] = dict(value=None, interval=None, reason="service gate")
    for k, minimum in LIMITS.items():
        bounds = estimates[k]["interval"]
        estimates[k]["pass"] = bool(bounds and bounds[0] >= minimum)
    q = estimates["F07"]["interval"]
    estimates["F07"]["equivalent"] = bool(q and q[0] >= -2 and q[1] <= 2)

    def breakdown(sub):
        out = {}
        for arm in SINGLE + PORT:
            k = "mixed." + arm
            ok = sub[k + ".ok"]
            hits = sub[k + ".hit"]
            out[arm] = dict(
                encounters=hits,
                verified=ok,
                conditional=ok / hits if hits else None,
                ns_per_verified=sub[k + ".ns"] / ok if ok else None,
            )
        return dict(cases=sub["cases"], arms=out)

    count = len(matrix) * 4
    return dict(
        blocks=len(matrix),
        forecast=estimates,
        means={k: v / count for k, v in sums.items()},
        by_family={str(k): breakdown(v) for k, v in strata.items()},
    )
