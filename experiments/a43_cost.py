"""Gross energy and amortisation. Repeated decisions have no inferential weight."""

from time import perf_counter_ns as wall, process_time_ns as cpu
import sys, json, statistics, tracemalloc
from a43_trial import records, search, start
from a43_learn import grammar, first, bit, SPACE, execute
from a43_world import outcome, rng, world
from f12_core import draw, raster, inspect
from e1_energy import Package


def energy(p):
    try:
        return p.read() if p else None
    except (ValueError, OSError):
        return None


def measure(p, f):
    a = energy(p)
    c = cpu()
    t = wall()
    v = f()
    dt = wall() - t
    dc = cpu() - c
    b = energy(p)
    return v, [dt, dc, (b - a) * 3.6e-9 if b and a and b > a else None]


def cheap(p, r):
    seed, d = r["seed"], r["domain"]
    truth, order, j = world(seed, d, 5)
    code = grammar()[0][r["modes"]["split"]["index"]]
    jobs = dict(
        direct=lambda x: outcome(d, 5, tuple(bit(x, i) for i in order), j),
        compact=lambda x: execute(code, x),
        lookup=lambda x: truth[x],
    )
    # Time full public assignments from integer keys, checking every route.
    times = {}
    for name in rng(seed, "timing").sample(list(jobs), 3):
        f = jobs[name]
        assert [f(x) for x in SPACE] == truth
        _, times[name] = measure(p, lambda: sum(f(x) for _ in range(80) for x in SPACE))
    return times


def image(seed, order, x):
    a, b, c, d, e, f, g = [bit(x, i) for i in order]
    return draw(
        5 if a else 6,
        (0.5 if b else 0.81, 0.5, 0.6 if c else 0.15, (8 * d + 4 * e + 2 * f + g) / 16),
    )


def expensive(p, seed):
    order = rng(seed, "permutation").sample(range(7), 7)

    def direct(x):
        return int(inspect(raster(image(seed, order, x)), 5)[0])

    def acquire():
        # Independent geometric stratification generates the confounded queue.
        ref = [int(all(bit(x, i) for i in order[:3])) for x in SPACE]
        ini, q, _, val, _ = start(seed, ref, order[-1])
        cache = {}

        def ask(x):
            assert x not in cache
            cache[x] = direct(x)
            return cache[x]

        m, log = search([(x, ask(x)) for x, _ in ini], q, ask, "split")
        checks = {x: ask(x) for x in SPACE if x not in cache}
        assert len(cache) == 128 and [cache[x] for x in SPACE] == ref
        if m.bit_count() != 1:
            return None, cache, len(log)
        code = grammar()[0][first(m)]
        if not all(execute(code, x) == checks[x] for x in checks):
            return None, cache, len(log)
        return code, cache, len(log)

    (code, cache, k), acq = measure(p, acquire)
    if not code:
        return dict(acquisition=acq, queries=k, cross=None)
    assert all(execute(code, x) == cache[x] for x in SPACE)
    order_x = rng(seed, "delivered").sample(SPACE, 128)
    vals, baseline = measure(p, lambda: [direct(x) for x in order_x])
    assert vals == [cache[x] for x in order_x]

    def bench(fn):
        _, v = measure(p, lambda: sum(fn(x) for _ in range(1024) for x in order_x))
        return v

    fast = bench(lambda x: execute(code, x))
    lookup = bench(cache.__getitem__)
    delta = baseline[0] / 128 - fast[0] / 131072
    return dict(
        queries=k,
        acquisition=acq,
        baseline=baseline,
        compact=fast,
        lookup=lookup,
        cross=int(acq[0] // delta) + 1 if delta > 0 else None,
    )


def study(n):
    _, rows = records(n)
    grammar.cache_clear()
    tracemalloc.start()
    t = wall()
    grammar()
    dt = wall() - t
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    try:
        p = Package()
    except (OSError, AttributeError):
        p = None
    try:
        simple = [cheap(p, r) for r in rows if r["level"] == 5]
        rings = [expensive(p, s) for s in range(3900000, 3900008)]
    finally:
        if p:
            p.close()
    return dict(
        build_traced=[dt, peak],
        cheap=simple,
        rings=rings,
        median_ns={
            k: statistics.median(v[k][0] for v in simple) / 10240 for k in simple[0]
        },
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(study(int(sys.argv[1]))))
