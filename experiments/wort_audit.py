# SPDX-License-Identifier: MPL-2.0
"""Reduce persisted records without invoking the interpreter."""

from collections import Counter
import numpy as np
from iris_world import check, oracle, worlds, held, typed


def review(panel, runs, choice, risk, flowers, timing):
    blocks = np.zeros((4, 5))
    routes = Counter()
    stages = Counter()
    for records in runs:
        check(len(records) == len(set(r["q"] for r in records)) == 768, "panel")
        for i, r in enumerate(records):
            g, b, f, z, s = r["g"], r["b"], r["f"], r["z"], r["s"]
            p = z[choice["graph"]]
            check((f, b) == (i // 192, i % 2), "frame balance")
            check(r["q"].split()[0] == ["count", "any", "no"][g[0]], "query")
            direction = ["left", "right"].index(
                next(w for w in r["q"].split() if w in ("left", "right"))
            )
            check(g[3] == (1 - direction if b else direction), "direction label")
            check(
                ["red", "blue", "purple", "cyan"][g[1]] + " objects" in r["q"]
                and ["green", "yellow", "brown", "gray"][g[2]] + " object" in r["q"],
                "entity label",
            )
            docs = worlds("wort/" + panel + "/" + str(i))
            check(
                r["outputs"] == ([list(oracle(p, x)) for x in docs] if p else []),
                "oracle",
            )
            check(all(r["q"][lo:hi] == w for w, (lo, hi) in s["spans"]), "provenance")
            check(r["plan"] == (typed(p) if p else None), "plan")
            for k, v in z.items():
                routes[k] += int(v == g if k != "cue" else v == [g])
            roles = (
                s["targets"] == [[g[1], g[4]]]
                and s["anchors"] == [g[2]]
                and s["reverse"] == b
                and not s["unresolved"]
            )
            stages.update(
                binding=int(roles),
                surface=int(s["relations"] == [abs(g[3] - b)]),
                plans=int(bool(p)),
                orientation=int(not s["unresolved"] and s["reverse"] == b),
                answer_pair=int(r["agreement"]),
                exact=int(p == g),
                rows=1,
            )
            exact = int(p == g)
            blocks[f] += [
                b * exact,
                b * (exact - int(z[choice["base"]] == g)),
                b * (exact - int(z["blind"] == g)),
                int(roles),
                int(held(g)) * (exact - int(z["slot"] == g)),
            ]
    blocks *= 100 / np.array([96, 96, 96, 192, 48]) / len(runs)
    draws = blocks[np.random.default_rng(35).integers(4, size=(2000, 4))].mean(axis=1)
    counters = Counter()
    work = Counter()
    costs = Counter()
    for i, r in enumerate(risk):
        kind, g = r["kind"], r["g"]
        values = r["runs"]
        a, e = values["index4"], values["full4"]
        gold = (
            [g, g[:3] + [1 - g[3], 0]]
            if kind == "or"
            else [g]
            if kind == "unique"
            else []
        )
        for k, v in values.items():
            check(
                v["scored"] == 96
                if k.startswith("full") and kind in ["unique", "or"]
                else k.startswith("full") or v["scored"] <= int(k.lstrip("indexflat")),
                "budget",
            )
            if kind == "or":
                work[k + "/complete"] += int(sorted(v["p"]) == sorted(gold))
                work[k + "/hits"] += sum(x in gold for x in v["p"])
                for key in ["scored", "generated", "nodes", "edges", "ns"]:
                    work[k + "/" + key] += v[key]
        if kind in ["unique", "or"]:
            counters["mismatch"] += int(
                (a["action"], sorted(a["p"])) != (e["action"], sorted(e["p"]))
            )
        if kind == "unique":
            counters["served"] += int(a["action"] == "preview" and a["p"] == gold)
        elif kind == "missing":
            counters["absent_preview"] += int(a["action"] == "preview")
        else:
            counters["wrong"] += int(a["action"] == "preview")
        docs = worlds("wort/risk/" + panel + str(i // 6))
        check(
            r["consequences"] == [[list(oracle(v, x)) for x in docs] for v in a["p"]],
            "risk oracle",
        )
        if len(r["consequences"]) == 2:
            x, y = r["consequences"]
            counters["same_then_different"] += int(
                x[0][1] == y[0][1] and x[1][1] != y[1][1]
            )
        costs.update(parse=r["parse"], validation=r["validation"])
    check(len(risk) == 576, "risk size")
    f6 = 100 * work["index4/complete"] / 96
    f7 = (
        100 * (1 - work["index4/scored"] / work["full4/scored"])
        if not counters["mismatch"] and f6 >= 90 and counters["served"] >= 87
        else None
    )
    acquisition = Counter()
    for r in flowers:
        for k, v in r["arms"].items():
            acquisition[k] += sum(v["verified"])
            costs[k + "/update"] += v["update"]
            costs[k + "/service"] += v["ns"]
            for j, image in enumerate(v["outputs"][:3]):
                if v["verified"][j]:
                    check(len(image) == [1, 3, 3][j], "count")
                    for obj in image:
                        check(
                            obj["color"] == r["c"]
                            and obj["kind"] == "flower"
                            and len(obj["points"]) == r["n"],
                            "concept",
                        )
                        if j == 2:
                            check(obj["anchor"] == 220 and obj["x"] < 190, "placement")
                        angles = np.unwrap([np.arctan2(y, x) for x, y in obj["points"]])
                        check(
                            np.allclose(
                                np.diff(angles), 2 * np.pi / r["n"], atol=0.00001
                            ),
                            "geometry",
                        )
    rates = {k: 100 * v / (7 * len(flowers)) for k, v in acquisition.items()}
    latency = {}
    for t, records in zip(timing, runs, strict=True):
        check(
            t["1"]["answers"] == [r["z"][choice["graph"]] for r in records[:96]],
            "timing graph",
        )
        check(
            t["slot"]["answers"] == [r["z"]["slot"] for r in records[:96]],
            "timing slots",
        )
        check(
            all(len(v["times"]) == 480 and min(v["times"]) > 0 for v in t.values()),
            "timing coverage",
        )
    for k in timing[0]:
        ns = [n for t in timing for n in t[k]["times"]]
        latency[k] = dict(
            median=float(np.median(ns)),
            p95=float(np.percentile(ns, 95)),
            bytes=timing[0][k]["storage"],
            startup=[t[k]["startup"] for t in timing],
            exact=sum(
                a == r["g"]
                for t, rs in zip(timing, runs)
                for a, r in zip(t[k]["answers"], rs)
            )
            / (96 * len(runs)),
        )

    def med(k):
        return latency[k]["median"]

    points = blocks.mean(axis=0).tolist() + [
        f6,
        f7,
        100 * counters["wrong"] / 384,
        rates["structured"],
        rates["natural"] - rates["structured"],
        med("1") / med("slot"),
        med("100") / med("1"),
    ]
    same = all(t["1"]["answers"] == t["100"]["answers"] for t in timing)
    return dict(
        F01_to_F12=points,
        F04="procedural proxy only",
        intervals=np.percentile(draws, [2.5, 97.5], axis=0).tolist(),
        routes=dict(routes),
        stages=dict(stages),
        risk=dict(counters),
        work=dict(work),
        cost_ns=dict(costs),
        acquisition=rates,
        latency_ns=latency,
        gates=[
            points[0] >= 80 and points[1] >= 5,
            points[4] >= 5,
            f7 is not None and f7 >= 50,
            points[8] >= 90 and points[8] - rates["absent"] >= 50,
            points[11] < 10 and same and latency["1"]["exact"] >= 0.8,
        ],
    )
