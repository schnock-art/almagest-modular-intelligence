"""Additional paired end-to-end windows with actual local energy where available."""

import json, tracemalloc
from statistics import median
from time import perf_counter_ns as now
from a43_cost import Package, measure
from f34_trial import (
    cases,
    route,
    build,
    delivery,
    observe,
    accepts,
    judge,
    rng,
    features,
    grade,
    paint,
)
from f34_text import parse, witness, Goal
from f34_art import valid
from f34_session import replay
from f34_extra import invariant
from m314_store import encode
from i_studio import raster


def job(i, kind):
    ref, text, *_ = cases(i)
    g = parse(text[1])["goals"][0]
    seed = 6200000 + i
    if kind == "direct":
        p = build(g, seed)
        rgb = delivery(g, p)
        return accepts(g, observe(rgb)) and judge(ref, rgb)
    if kind == "adaptive":
        # Skip preview on clean valid plans. At most one independent retry.
        p = build(g, seed, 0, "aware")
        if valid(g, p):
            rgb = delivery(g, p)
            if accepts(g, observe(rgb)):
                return judge(ref, rgb)
        return route(g, seed, True)[1]
    return route(g, seed, kind == "preview", 8, "grid" if kind == "grid" else "aware")[
        1
    ]


def study():
    names = ["direct", "analytical", "preview", "grid", "adaptive"]
    g, text, _, amb, _ = cases(1)
    p = build(g, 1)
    b = paint(g, p)
    rgb = raster(b)
    z = parse(amb)
    ps = dict(
        parse=lambda: parse(text[1]),
        goal=lambda: Goal("flowers", 4),
        clarify=lambda: witness(z["goals"]),
        concept=lambda: grade(g, features(p)),
        generate=lambda: build(g, 1, 0, "aware"),
        validate=lambda: valid(g, p),
        render=lambda: raster(b),
        observe=lambda: observe(rgb),
        correct=lambda: delivery(g, p, "swap", True),
        store=lambda: encode(g.record()),
        edits=lambda: replay(
            "Draw five mostly warm flowers.",
            ["Make the flowers warmer.", "Restore the original."],
        ),
    )
    phases = {}
    for k, f in ps.items():
        loops = 3 if k in ("render", "observe", "edits", "correct") else 100
        times = []
        f()
        for _ in range(5):
            t = now()
            for _ in range(loops):
                f()
            times.append((now() - t) / loops)
        tracemalloc.start()
        f()
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        phases[k] = [median(times), peak]
    t = now()
    invariant(42)
    phases["discovery_plus_verification"] = [now() - t, None]
    try:
        pack = Package()
    except (AttributeError, OSError):
        pack = None
    windows = []
    try:
        for k in names:
            job(0, k)
        for j in range(4):
            for k in rng(j, "window").sample(names, len(names)):
                repeats = 1 if k == "preview" else 5
                v, cost = measure(
                    pack,
                    lambda: sum(
                        job(i, k) for _ in range(repeats) for i in range(j, 48, 4)
                    ),
                )
                windows.append([k, repeats, v, *cost])
    finally:
        if pack:
            pack.close()
    summary = {}
    for k in names:
        r, v, t, c, e = zip(*(a[1:] for a in windows if a[0] == k))
        summary[k] = [
            sum(v) / r[0],
            sum(t) / sum(v) / 1e6,
            sum(c) / sum(v) / 1e6,
            sum(e) / sum(v) if None not in e else None,
        ]
    return dict(phases=phases, windows=windows, summary=summary)


if __name__ == "__main__":
    print(json.dumps(study()))
