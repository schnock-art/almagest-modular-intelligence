# SPDX-License-Identifier: MPL-2.0
"""Read-only Round 035 reduction. No imports from the evaluated reader."""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
import math
import os
from pathlib import Path
from statistics import median
import numpy as np


def digest(obj):
    return sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify_flower(i, v, c, n):
    if i >= 3:
        expected = [n + n + n + n, False, "contradiction", True][i - 3]
        return type(v) is type(expected) and v == expected
    if not isinstance(v, list) or len(v) != [1, 3, 3][i]:
        return False
    xs = sorted(x["x"] for x in v)
    if any(b - a < 48 for a, b in zip(xs, xs[1:])):
        return False
    for x in v:
        if (
            x["color"] != c
            or x["kind"] != "flower"
            or x["anchor"] != (220 if i == 2 else None)
        ):
            return False
        if i == 2 and x["x"] + 24 >= 190:
            return False
        pts = [complex(*p) for p in x["points"]]
        if len(pts) != n or any(abs(abs(z) - 17) > 1e-4 for z in pts):
            return False
        if any(
            abs(abs(z - y) - 34 * math.sin(math.pi / n)) > 1e-4
            for z, y in zip(pts, pts[1:] + pts[:1])
        ):
            return False
    return True


def reduce_panel(read, p, opening):
    runs = [read(p + str(i)) for i in (51, 52, 53)]
    risk, flowers = read(p + "risk"), read(p + "flowers")
    times = [read(p + "timing" + str(i)) for i in (51, 52, 53)]
    require(
        read(p + "audit") == digest([opening, runs, risk, flowers, times]), "panel seal"
    )
    summary = read(p + "summary")
    blocks = []
    errors = Counter()
    for run in runs:
        require(len(run) == len({x["q"] for x in run}) == 768, "text census")
        require(
            {(x["f"], x["b"], *x["g"]) for x in run}
            == set(
                product(
                    range(4), range(2), range(3), range(4), range(4), range(2), range(1)
                )
            ),
            "cross",
        )
        for x in run:
            z = x["z"]
            errors[
                tuple(
                    i
                    for i, (a, b) in enumerate(zip(z["slot"], x["g"], strict=True))
                    if a != b
                )
            ] += 1
            require(z["blind"] in (None, x["g"]), "ablation")
            require(z["grammar"] == x["g"] and x["agreement"], "grammar and execution")
    for f in range(4):
        rows = [x for run in runs for x in run if x["f"] == f]
        inv = [x for x in rows if x["b"]]
        held = [x for x in rows if sum(x["g"]) % 4 == 0]

        def pct(group, arm):
            return 100 * sum(x["g"] == x["z"][arm] for x in group) / len(group)

        roles = 0
        for x in rows:
            s = x["s"]
            subj, ref = [
                next(s["spans"][i][0] for i, edge in s["edges"] if edge == k)
                for k in ("subject", "reference")
            ]
            target = ["red", "blue", "purple", "cyan"][x["g"][1]]
            anchor = ["green", "yellow", "brown", "gray"][x["g"][2]]
            roles += [subj, ref] == ([anchor, target] if x["b"] else [target, anchor])
        exact = pct(inv, "graph")
        blocks.append(
            [
                exact,
                exact - pct(inv, "grammar"),
                exact - pct(inv, "blind"),
                100 * roles / len(rows),
                pct(held, "graph") - pct(held, "slot"),
            ]
        )
    draws = np.random.default_rng(35).integers(4, size=(2000, 4))
    intervals = np.percentile(
        np.asarray(blocks)[draws].mean(axis=1), [2.5, 97.5], axis=0
    )
    require(np.allclose(intervals, summary["intervals"]), "intervals")
    points = list(np.mean(blocks, axis=0))
    require(
        Counter(x["kind"] for x in risk)
        == dict.fromkeys(
            ["unique", "or", "conflict", "missing", "negation", "exclusion"], 96
        ),
        "strata",
    )
    complete = wrong = served = local = full = diverged = 0
    for x in risk:
        a, b = [x["runs"][k + "4"] for k in ("index", "full")]
        if x["kind"] in ("or", "unique"):
            require(
                sorted(a["p"]) == sorted(b["p"]) and a["action"] == b["action"],
                "service",
            )
        if x["kind"] == "unique":
            served += a["p"] == [x["g"]] and a["action"] == "preview"
        elif x["kind"] != "missing":
            wrong += a["action"] == "preview"
        if x["kind"] == "or":
            complete += sorted(a["p"]) == [x["g"][:3] + [r, 0] for r in (0, 1)]
            local += a["scored"]
            full += b["scored"]
            u, v = x["consequences"]
            diverged += u[0][1] == v[0][1] and u[1][1] != v[1][1]
    require(
        min(complete, served) >= 87
        and diverged == summary["risk"]["same_then_different"],
        "F07 eligibility",
    )
    points.extend([100 * complete / 96, 100 * (full - local) / full, 100 * wrong / 384])
    require(len({r["word"] for r in flowers}) == len(flowers) == 24, "names")
    counts = Counter()
    for x in flowers:
        for k, v in x["arms"].items():
            flags = [
                verify_flower(i, y, x["c"], x["n"]) for i, y in enumerate(v["outputs"])
            ]
            require(len(flags) == 7 and flags == v["verified"], "flower recheck")
            counts[k] += sum(flags)
    points.extend(
        [
            100 * counts["structured"] / 168,
            100 * (counts["natural"] - counts["structured"]) / 168,
        ]
    )

    def latency(k):
        ns = [v for t in times for v in t[k]["times"]]
        require(len(ns) == 1440 and min(ns) > 0, "warm observations")
        return median(ns)

    points.extend([latency("1") / latency("slot"), latency("100") / latency("1")])
    matched = all(
        t["1"]["answers"] == t["100"]["answers"] == [x["g"] for x in run[:96]]
        for t, run in zip(times, runs, strict=True)
    )
    gates = [
        points[0] >= 80 and points[1] >= 5,
        points[4] >= 5,
        points[6] >= 50,
        points[8] >= 90 and counts["structured"] - counts["absent"] >= 84,
        matched and points[-1] < 10,
    ]
    require(
        np.allclose(points, summary["F01_to_F12"], rtol=0, atol=1e-10)
        and gates == summary["gates"],
        "forecast ledger",
    )
    print(
        p,
        "F04 proxy only",
        [round(float(v), 6) for v in points],
        gates,
        dict(errors),
        dict(counts),
        diverged,
    )


def audit(root):
    pin = digest(json.loads((root / "manifest").read_bytes())["data"])

    def read(name):
        r = json.loads((root / name).read_bytes())
        body = json.dumps(r["data"], sort_keys=True, separators=(",", ":")).encode()
        require(sha256(pin.encode() + body).hexdigest() == r["hash"], name)
        return r["data"]

    manifest = read("manifest")
    require(manifest["profile"] == "Study", "profile")
    here = Path(__file__).resolve().parent
    for name, h in manifest["source"].items():
        path = next(
            d / name
            for d in (here, here.parent / "docs", here.parent / "scripts")
            if (d / name).is_file()
        )
        require(sha256(path.read_bytes()).hexdigest() == h, name)
    for seed, h in manifest["weights"].items():
        require(
            sha256(
                (root.parents[1] / "L5C-1" / "Study" / (seed + "-96.npy")).read_bytes()
            ).hexdigest()
            == h,
            "weight",
        )
    f = read("freeze")
    dev = read("development")
    require(
        f
        == dict(
            pin=pin,
            selection=dev,
            training=digest(read("training")),
            diagnostics=digest(read("diagnostics")),
        ),
        "freeze",
    )
    require(
        dev["graph"] == "graph"
        and dev["base"] == "grammar"
        and dev["score"]["graph"] == dev["score"]["grammar"] == dev["n"] == 1728,
        "selection",
    )
    opening = read("opening")
    require(opening == digest(f), "opening")
    print(pin, read("resources"))
    for p in ("protected", "confirmation"):
        reduce_panel(read, p, opening)


if __name__ == "__main__":
    audit(Path(os.environ["LOCALAPPDATA"]) / "Almagest/Wort-1/Study")
