"""Supplemental economics. Separate diagnostic clocks and peak allocation probes."""

import time, subprocess, tracemalloc, json, statistics
from dataclasses import asdict
from a12 import BENCH, program
from analog import (
    acquire,
    bind,
    recipe,
    execute,
    mapping,
    transfer,
    validate,
    cached,
    retrieve,
    profile,
    view,
)
from analog_world import direct, paired, stream, wake
from e42_local import Meter
from m314_store import encode


def scale():
    out = {}
    for family in ("fork", "pipeline", "transit"):
        from analog_world import show, grow

        for n in (4, 6, 8, 9):
            links = grow(family, n, stream(997000 + n, "scale"))
            a, b = [show(links, n, stream(997000 + n, k)) for k in ("left", "right")]

            def case():
                return mapping(a, b, "whole")

            samples = []
            for _ in range(7):
                start = time.perf_counter_ns()
                hits, work, cut = case()
                samples.append(time.perf_counter_ns() - start)
            out[f"{family}-{n}"] = [
                len(links),
                len(hits),
                work,
                cut,
                statistics.median(samples),
            ]
    for n in (1, 12, 48):
        bank, t, g, _ = wake(997110, "grove", 0, n)
        out[f"bank-{n}"] = [
            len(encode([asdict(k) for k in bank])),
            probe(lambda: retrieve(bank, t, g), 30),
        ]
    return out


def probe(f, n):
    samples = []
    for _ in range(5):
        start = time.perf_counter_ns()
        for _ in range(n):
            f()
        samples.append((time.perf_counter_ns() - start) / n)
    tracemalloc.start()
    try:
        f()
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return [statistics.median(samples), peak]


def economics(w):
    import psutil

    proc = psutil.Process(w.pid)
    s, t, _ = paired(997221, "pipeline")
    k = acquire(s, "spread")
    x = mapping(s, t, "spread")[0][0]
    expected = direct(t, "spread")
    cached.cache_clear()
    p = transfer(k, t, "spread", x)
    jobs = {
        "direct": lambda: bind(recipe("spread"), t, t.root, t.limit),
        "fresh": lambda: transfer(k, t, "spread", mapping(s, t, "spread")[0][0]),
        "hit": lambda: transfer(k, t, "spread", cached(k, t, "spread")),
        "given": lambda: transfer(k, t, "spread", x),
    }
    for job in jobs.values():
        assert execute(w, job()) == expected
    assert execute(w, bind(k.code, s, s.root, s.limit)) == direct(s, "spread")

    def batch(name):
        job = jobs[name]
        for _ in range(4096):
            v = execute(w, job())
            if v != direct(t, "spread"):
                raise RuntimeError("wrong answer")

    meta = {}
    meter = Meter()
    try:
        for i in range(4):
            names = list(jobs)
            stream(997300 + i, "window").shuffle(names)
            for name in names:
                rec, _ = meter.observe(proc, lambda: batch(name))
                meta.setdefault(name, []).append(
                    [rec["ns"], rec["cpu"], rec["pkg"], rec["peak"]]
                )
    finally:
        meter.close()
    phases = dict(
        acquire=lambda: acquire(s, "spread"),
        retain=lambda: encode(asdict(k)),
        profile=lambda: profile(view(s, "spread")),
        match=lambda: mapping(s, t, "spread"),
        validate=lambda: validate(k, t, "spread", x),
        execute=lambda: execute(w, p),
        verify=lambda: direct(t, "spread"),
        empty=lambda: None,
    )
    phases.update(jobs)
    for name, seq in [
        ("simple", ["domain", "cardinality"]),
        ("redundant", ["closure", "domain", "cardinality"]),
    ]:
        q = program(
            [dict(relation=[1, 1, sorted(s.edges())])],
            *((op, i) for i, op in enumerate(seq)),
        )
        assert execute(w, q) == len({u for u, v in s.edges()})
        phases[name] = lambda q=q: execute(w, q)

    def detect():
        return [
            op
            for i, op in enumerate(seq)
            if not (op == "closure" and seq[i + 1 : i + 2] == ["domain"])
        ]

    phases["recognize_pattern"] = detect
    return dict(
        windows=meta,
        phases={n: probe(f, 128) for n, f in phases.items()},
        scale=scale(),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        print(json.dumps(economics(w), indent=2))
        w.stdin.close()
        assert w.wait() == 0
