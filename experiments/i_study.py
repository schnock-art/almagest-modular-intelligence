"""Frozen paired study and private checkpoints."""

import random
import tracemalloc
import uuid

from i_consumer import judge, view
from i_studio import (
    GOLD,
    RED,
    brief,
    build,
    cached,
    choose,
    digest,
    encode,
    geometry,
    mark,
    now,
    permit,
    points,
    pool,
    predict,
    publish,
    raster,
    sense,
    svg,
)
from m314_store import exclusive, read, save, signature
from o1_ports import HOME, guard

FAMILIES = {
    "wheel": [6, 8, 10, 12, 14, 16],
    "mirror": [3, 4, 5, 6, 7, 8],
    "tiles": [2, 3, 4, 5, 3, 5],
    "gasket": [1, 2, 3, 1, 2, 3],
}
POLICIES = "first random cheap geometry pixels combined budget selective".split()
FAULTS = "clean transient shift layer mono".split()


def timed(c, k, fn, *args):
    t = now()
    out = fn(*args)
    c[k] = c.get(k, 0) + now() - t
    return out


def send(g, b):
    name = "sim-" + uuid.uuid4().hex + ".svg"
    t = permit(name, digest(encode(g)))
    actual = publish(t, b, lambda: digest(encode(g)))
    if actual != b:
        raise ValueError("changed")
    return name, actual


def route(g, disk):
    cost = {}
    records = []
    obs, s = {"count": 0}, []
    candidates = timed(cost, "generation", pool, g)[:3]
    for i in range(4):
        c = (
            candidates[i]
            if i < 3
            else dict(candidates[-1], front=True, ink=GOLD, radius=7)
            if obs["count"] != g["count"] or not geometry(g, s)
            else candidates[-1]
        )
        s = timed(cost, "build", build, g, c)
        b = timed(cost, "encode", svg, s)
        file = None
        if disk or i == 3:
            file, b = timed(cost, "publication", send, g, b)
        rgb = timed(cost, "raster", raster, b)
        obs = timed(cost, "sense", sense, rgb)
        score = timed(cost, "verify", judge, g, b)
        records.append([digest(b), digest(rgb.tobytes()), obs, score, file])
    return dict(cost=cost, records=records)


def operational(g, policy):
    cost = {}
    cs = timed(cost, "generation", pool, g)
    start = now()
    k = 8
    if policy == "first" or (
        policy == "selective"
        and cs[0]["radius"] >= g["min_radius"]
        and cs[0]["front"]
        and cs[0]["ink"] == GOLD
    ):
        k = 0
    cost["trigger"] = now() - start
    ps = [timed(cost, "simulation", predict, g, c) for c in cs[:k]]
    i = timed(cost, "choice", choose, g, ps, policy) if ps else 0
    c = cs[i]
    b = timed(cost, "encode", svg, timed(cost, "build", build, g, c))
    file, b = timed(cost, "publication", send, g, b)
    verdict = timed(cost, "verify", judge, g, b)
    return dict(
        cost=cost,
        file=file,
        index=i,
        sha=digest(b),
        verdict=verdict,
        simulations=k,
        discarded=sum(p["ns"] for j, p in enumerate(ps) if i != j),
    )


def correction(g, f, p):
    cost = {}
    base = dict(pool(g)[0], front=True, ink=GOLD, radius=7)
    steps = []
    proposal = []
    index = x = y = r = 0
    dx = 0
    missing = False
    for i in range(2):
        start = now()
        if i == 0 or p in ("fresh", "blind"):
            s = build(g, base)
        elif p == "alternative":
            cs = pool(g)
            ps = [predict(g, c) for c in cs]
            s = build(g, cs[choose(g, ps, "combined")])
        else:
            # Edit a retained proposal with a measured signed offset or foreground order.
            s = [m.copy() for m in proposal]
            if p in ("geometry", "combined") and dx:
                s[index] = mark("circle", [x - dx, y, r], GOLD)
            if p in ("pixels", "combined") and missing:
                s[-2], s[-1] = s[-1], s[-2]
        if i and p == "blind":
            s[-1][2] = RED
        proposal = s.copy()
        actual = s.copy()
        if f == "shift":
            last = -1 if s[-1][0] == "circle" else -2
            x, y, r = s[last][1]
            actual[last] = mark("circle", [x + 9, y, r], s[last][2])
        if f == "layer":
            actual[-2], actual[-1] = actual[-1], actual[-2]
        if f == "transient" and not i:
            actual.pop()
        cost["work"] = cost.get("work", 0) + now() - start
        b = timed(cost, "encode", svg, actual)
        file, b = timed(cost, "publication", send, g, b)
        mode = "mono" if f == "mono" else "native"
        geo = timed(cost, "geometry", geometry, g, actual)
        obs = timed(cost, "observe", sense, timed(cost, "view", view, b, mode))
        missing = obs["count"] < g["count"]
        index = len(s) - 1
        x, y, r = s[index][1] if s[index][0] == "circle" else (0, 0, 0)
        dx = (
            actual[index][1][0] - points(g["kind"], g["n"])[-1][0]
            if len(actual) == len(s) and actual[index][0] == "circle"
            else 0
        )
        steps.append(dict(file=file, sha=digest(b), obs=obs, geometry=geo))
        if (
            i
            or (p == "geometry" and geo)
            or (p == "pixels" and not missing)
            or (p in ("combined", "alternative") and geo and not missing)
        ):
            break
    return dict(cost=cost, steps=steps, fault=f, policy=p)


def shadow(g):
    ps = [predict(g, c) for c in pool(g)]
    frozen = {str(k): {p: choose(g, ps[:k], p) for p in POLICIES} for k in (1, 2, 4, 8)}
    stamp = digest(encode([ps, frozen]))
    outcomes = {}
    for mode in ("native", "thumbnail", "crop", "mono"):
        outcomes[mode] = [judge(g, svg(build(g, p["candidate"])), mode) for p in ps]
    return dict(predictions=ps, choices=frozen, stamp=stamp, outcomes=outcomes)


def reuse(g):
    key = (g["kind"], g["n"])
    cached.cache_clear()
    cost = {}
    c = pool(g)[0]
    first = timed(cost, "cold", build, g, c, True)
    for i in range(80):
        for flag in [i % 2 == 0, i % 2 != 0]:
            scene = timed(cost, "hit" if flag else "fresh", build, g, c, flag)
            if scene != first:
                raise ValueError("cache")
            if not timed(cost, "validation", lambda: scene == first):
                raise ValueError("stale")
    cost["transfer"] = len(encode(cached(*key)))
    return cost


def block(m, g):
    rng = random.Random(g["seed"])

    def measure(fn, *args):
        meta, out = m.observe(None, lambda: fn(*args))
        if "error" in out:
            raise ValueError(out)
        meta.pop("samples")
        return dict(meter=meta, row=out)

    jobs = {
        "disk": (route, g, True),
        "memory": (route, g, False),
        **{p: (operational, g, p) for p in ("first", "selective", "combined")},
    }
    order = list(jobs)
    rng.shuffle(order)
    d = {k: measure(*jobs[k]) for k in order}
    d["goal"] = g
    d["shadow"] = measure(shadow, g)
    d["reuse"] = reuse(g)
    controls = {}
    for p in rng.sample(
        ["fresh", "blind", "geometry", "pixels", "combined", "alternative"], 6
    ):
        controls[p] = measure(lambda: dict(items=[correction(g, f, p) for f in FAULTS]))
    for a in controls.values():
        for trial in a["row"]["items"]:
            for step in trial["steps"]:
                b = (HOME / step["file"]).read_bytes()
                if digest(b) != step["sha"]:
                    raise ValueError("mutation")
                step["judge"] = timed(
                    trial["cost"],
                    "audit",
                    judge,
                    g,
                    b,
                    "mono" if trial["fault"] == "mono" else "native",
                )
    d["controls"] = controls
    return d


def key():
    return digest(
        encode(
            signature(
                [
                    "experiments/" + p
                    for p in [
                        "i_studio.py",
                        "i_consumer.py",
                        "i_study.py",
                        "o1_art.py",
                        "o1_ports.py",
                        "m314_store.py",
                        "e42_local.py",
                    ]
                ]
            )
        )
    )


def run(n, pilot):
    from e42_local import Meter

    guard()
    token = key()
    m = Meter()
    try:
        dev = brief("wheel", 9, 100)
        tracemalloc.start()
        shadow(dev)
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        jobs = (
            [dev]
            if pilot
            else [
                brief(f, v, 73000 + 10 * j + i)
                for j, (f, ns) in enumerate(FAMILIES.items())
                for i, v in enumerate(ns)
            ]
        )
        random.Random(83).shuffle(jobs)
        for j, g in enumerate(jobs):
            path = HOME / f"i-{'pilot' if pilot else 'run'}-{n}-{j}.bin"
            with exclusive(path.with_suffix(".lock")):
                if path.exists():
                    read(path, token)
                else:
                    save(path, token, dict(block(m, g), warm_peak=peak))
    finally:
        m.close()
    print("complete", len(jobs), token)
