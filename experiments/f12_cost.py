"""Exploratory lifecycle windows, including failures, O1 render and blind acceptance."""

import json, time, tracemalloc, statistics
from f12_core import (
    rng,
    ART,
    grades,
    valid,
    pool,
    aggregate,
    choose,
    draw,
    inspect,
    raster,
    Concept,
    concept,
    Reading,
    METHODS,
)
from e1_energy import Package
from math import prod


def deliver(seed, k, route):
    n = 5 + seed % 3
    from itertools import islice

    ps = list(islice(pool(seed, "random"), k))
    ok = [i for i, p in enumerate(ps) if valid(n, p)]
    if route == "preview":
        # Independently render a fresh delivery, even after a successful preview.
        hits = [i for i in ok if inspect(raster(draw(n, ps[i])), n)[0]]
        order = (hits or ok)[:1]
    elif route == "analytic":
        order = sorted(
            ok,
            key=lambda i: (
                (ps[i][0] - 0.5) ** 2 + (ps[i][1] - 0.5) ** 2 > (25 / 120) ** 2
                or not 55 <= 28 + 66 * ps[i][2] <= 78
            ),
        )[:1]
    else:
        g = {i: grades(ps[i], ART) for i in ok}
        order = []
        for _ in range(2 if route == "retry" else 1):
            if not g:
                break
            i = choose(g, "product")
            order.append(i)
            del g[i]
    return any(inspect(raster(draw(n, ps[i])), n)[0] for i in order)


def costs():
    p = ART
    g = grades(p, ART)
    blob = draw(5, p)
    img = raster(blob)
    r = Reading(0.23, 0.02, "px", "local", "test")

    def new():
        return Concept("near", "distance", "px", "local", 1)

    c = new()
    arr = [i / 100 for i in range(64)]
    jobs = dict(
        construct=new,
        context=lambda: statistics.median(arr),
        membership=lambda: c.evaluate(r),
        typed=lambda: aggregate(g, "product"),
        plain=lambda: prod(x.value for x in g),
        four=lambda: grades(p, ART),
        lookup=lambda: concept("0", 0.45),
        stream=lambda: rng(3, "example"),
        validation=lambda: valid(5, p),
        serialize=lambda: draw(5, p),
        render=lambda: raster(blob),
        observe=lambda: inspect(img, 5),
        retry_output=lambda: inspect(raster(draw(5, p)), 5),
    )
    for m in METHODS:
        jobs["pool64_" + m] = lambda m=m: list(pool(5, m))
    phases = {}
    for name, f in jobs.items():
        f()
        run = 10 if name in ("observe", "render", "retry_output") else 200
        times = []
        for _ in range(7):
            st = time.perf_counter_ns()
            for _ in range(run):
                f()
            times.append((time.perf_counter_ns() - st) / run)
        tracemalloc.start()
        f()
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        phases[name] = [statistics.median(times), peak]
    try:
        pack = Package()
    except (OSError, AttributeError):
        pack = None

    def energy():
        try:
            return pack.read() if pack else None
        except (OSError, ValueError):
            return None

    windows = []
    try:
        for i in range(4):
            methods = ["product16", "product64", "retry64", "analytic64", "preview64"]
            rng(i, "window").shuffle(methods)
            for name in methods:
                k = int(name[-2:])
                route = name[:-2]
                deliver(4, k, route)
                reps = 1 if route == "preview" else 24
                a = energy()
                cpu = time.process_time_ns()
                start = time.perf_counter_ns()
                wins = sum(
                    deliver(2300000 + 4 * i + j, k, route)
                    for _ in range(reps)
                    for j in range(4)
                )
                dt = time.perf_counter_ns() - start
                cpu = time.process_time_ns() - cpu
                b = energy()
                windows.append(
                    [
                        name,
                        4 * reps,
                        wins,
                        dt,
                        cpu,
                        (b - a) * 3.6e-9 if a and b and b > a else None,
                    ]
                )
    finally:
        if pack:
            pack.close()
    out = {}
    for m in methods:
        n, w, t, c, e = zip(*(row[1:] for row in windows if row[0] == m))
        out[m] = [
            sum(w) * 16 / sum(n),
            sum(t) / sum(n) / 1e6,
            sum(c) / sum(n) / 1e6,
            sum(e) / sum(w) if sum(w) and None not in e else None,
        ]
    return dict(phases=phases, windows=windows, summary=out)


if __name__ == "__main__":
    print(json.dumps(costs()))
