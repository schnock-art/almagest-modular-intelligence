"""Paired finite census with resumable blocks."""

import random
import time
import tracemalloc
import uuid
from copy import deepcopy

from m314_store import exclusive, read, save, signature
from o1_art import construct, flags, observe, parse, perturb, raster, repair, svg
from o1_judge import score
from o1_ports import (
    HOME,
    PIN,
    ROOT,
    consume,
    digest,
    direct,
    encode,
    execute,
    guard,
    permit,
    plan,
    publish,
    result,
)

FAULTS = "clean outside stroke collision hidden faint hue missing clip".split()
POLICIES = "single geometry pixels combined blind fresh".split()
KINDS = "graph document resource function statistics trace".split()
LAYOUTS = dict(
    row="in a row", column="in a column", grid="in a grid", orbit="around a circle"
)


def timed(cost, key, fn, *args):
    t = time.perf_counter_ns()
    try:
        return fn(*args)
    finally:
        cost[key] = cost.get(key, 0) + time.perf_counter_ns() - t


def ticket(ext, g):
    return permit("trial-" + uuid.uuid4().hex + "." + ext, digest(encode(g)))


def cycle(g, fault, policy, name=None):
    cost = {}
    steps = []
    obs = []
    for i in range(3):
        auth = permit(name, digest(encode(g))) if name and i == 0 else ticket("svg", g)
        if i == 0:
            s = perturb(timed(cost, "construct", construct, g), fault)
        else:
            s = timed(cost, "repair", repair, g, s, obs, policy)
        b = timed(cost, "encode", svg, s)
        actual = timed(cost, "deliver", publish, auth, b, lambda: digest(encode(g)))
        if b != actual:
            raise ValueError("publication changed")
        obs = []
        if policy in ("pixels", "combined"):
            obs = timed(cost, "observe", observe, timed(cost, "raster", raster, actual))
        geo, pix = timed(cost, "check", flags, g, s, obs)
        again = dict(
            single=False,
            geometry=geo,
            pixels=pix,
            combined=geo or pix,
            blind=True,
            fresh=i == 0,
        )[policy]
        repeat = any(a["scene"] == s for a in steps)
        steps.append(
            dict(
                scene=s,
                file=auth[1],
                sha=digest(b),
                size=len(b),
                observation=obs,
                geometry=geo,
                pixels=pix if obs or policy in ("pixels", "combined") else None,
            )
        )
        if repeat or not again:
            break
    return dict(goal=g, policy=policy, fault=fault, steps=steps, cost=cost)


def evaluate(row):
    for step in row["steps"]:
        b = (HOME / step["file"]).read_bytes()
        if digest(b) != step["sha"] or b != svg(step["scene"]):
            raise ValueError("changed bytes")
        step["pass"] = timed(
            row["cost"], "external", lambda: score(row["goal"], b, raster(b))
        )
    return row


def table(kind, k):
    cost = {}
    d = timed(cost, "source", result, kind, k)
    records = []
    for fmt in ("csv", "json", "txt"):
        auth = ticket(fmt, d)
        p = timed(cost, "search", plan, kind, fmt)
        fixed = plan(kind, fmt, "fixed")
        prior = plan("table", "csv")
        plans = {
            "search": p,
            "adapt": plan(kind, fmt, "adapt", prior),
            "cache": plan(kind, fmt, "cache", p),
            "authored": plan(kind, fmt, "authored"),
        }
        b = timed(cost, "direct", direct, d, fmt)
        discovered = execute(d, p)
        matches = {
            m: timed(cost, m + "Exec", execute, d, path) == b
            for m, path in plans.items()
        }
        actual = timed(
            cost, "delivery", publish, auth, discovered, lambda: digest(encode(d))
        )
        ok = timed(cost, "consumer", consume, actual, fmt, d)
        negatives = {}
        for field, value in [
            ("value", 99999),
            ("unit", "wrong"),
            ("interval", None),
            ("frame", "other"),
            ("id", "swap"),
            ("sign", None),
            ("missing", None),
            ("duplicate", None),
            ("truncate", None),
        ]:
            x = deepcopy(d)
            rows = x["rows"]
            if field == "sign":
                neg = next(
                    (
                        r
                        for r in rows
                        if isinstance(r["value"], (float, int)) and r["value"] < 0
                    ),
                    None,
                )
                if not neg:
                    continue
                neg["value"] *= -1
            elif field == "frame":
                x["frame"] = value
            elif field == "missing":
                rows.pop()
            elif field == "duplicate":
                rows.append(rows[0])
            elif field == "id":
                rows[0]["id"], rows[1]["id"] = rows[1]["id"], rows[0]["id"]
            elif field != "truncate":
                rows[0][field] = value
            if x == d and field != "truncate":
                continue
            negatives[field] = consume(
                b[: len(b) // 2] if field == "truncate" else direct(x, fmt), fmt, d
            )
        times = {}
        for m in plans:
            prev = p if m == "cache" else prior
            timed(times, m, lambda: [plan(kind, fmt, m, prev) for _ in range(200)])
        records.append(
            dict(
                file=auth[1],
                size=len(actual),
                ok=ok,
                matches=matches,
                fixed=bool(fixed),
                negative=negatives,
                planning200=times,
            )
        )
    return dict(kind=kind, k=k, outputs=records, cost=cost)


def visual(g, meter, rng, faults):
    kind, n, r = g
    q = f"{'Arrange' if n % 2 else 'Sketch'} {n} red circles {LAYOUTS.get(kind, 'inside a blue square without overlapping')}."
    cost = {}
    try:
        matched = timed(cost, "language", parse, q) == g
    except ValueError:
        matched = False
    coords = [m[1][:2] for m in construct(g)[1:]]
    variants = {}
    for m in ("authored", "explicit", "compose", "solve"):
        b = svg(timed(cost, m, construct, g, m, coords))
        variants[m] = score(g, b, raster(b))
    jobs = list(POLICIES)
    rng.shuffle(jobs)
    trials = []
    windows = {}
    for p in jobs:
        order = list(faults)
        rng.shuffle(order)
        meta, group = meter.observe(None, lambda: [cycle(g, f, p) for f in order])
        if isinstance(group, dict):
            raise RuntimeError(group)
        meta.pop("samples")
        windows[p] = meta
        trials.extend(group)
    return dict(
        g=g,
        language=matched,
        q=q,
        cost=cost,
        variants=variants,
        trials=trials,
        windows=windows,
    )


def key():
    return digest(
        encode(
            [
                PIN,
                signature(
                    sorted(
                        str(p.relative_to(ROOT))
                        for p in (ROOT / "experiments").glob("o1_*.py")
                    )
                ),
            ]
        )
    )


def run(n, pilot=False):
    from e42_local import Meter

    guard()
    token = key()
    meter = Meter()
    try:
        g = ("square", 5, 8)
        tracemalloc.start()
        evaluate(cycle(g, "missing", "combined"))
        allocation = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        jobs = (
            [("table", 1), g]
            if pilot
            else [(k, v) for k in KINDS for v in (1, 1000)]
            + [(l, i, 6 + i % 3) for l in LAYOUTS for i in range(4, 10)]
        )
        random.Random(714).shuffle(jobs)
        for i, j in enumerate(jobs):
            path = HOME / f"{'pilot' if pilot else 'run'}-{n}-{i}.bin"
            with exclusive(path.with_suffix(".lock")):
                if path.exists():
                    read(path, token)
                    continue
                meta, row = meter.observe(
                    None,
                    lambda: (
                        table(*j)
                        if len(j) == 2
                        else visual(
                            j,
                            meter,
                            random.Random(i),
                            ["clean", "missing"] if pilot else FAULTS,
                        )
                    ),
                )
                if "error" in row:
                    raise ValueError(row)
                for trial in row.get("trials", []):
                    evaluate(trial)
                meta.pop("samples")
                save(path, token, dict(row=row, meter=meta, warm_peak=allocation))
    finally:
        meter.close()
    print("completed", len(jobs), "blocks", token)
