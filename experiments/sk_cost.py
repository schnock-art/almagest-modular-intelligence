"""Supplemental CPU and gross energy windows, including rejected and recovered work."""

import json
from dataclasses import asdict
from time import perf_counter_ns as now
from statistics import median
from sk_class import FAMILIES, problem, execute, teach, rng, grammar
from sk_trial import (
    factory,
    Host,
    offer,
    binding,
    local,
    reconstruct,
    opposite,
    inspect,
)
from a43_cost import Package, measure
from m314_store import encode


def sample(i):
    code, ref, school, pool, val, test = problem(7700000 + i, FAMILIES[i % 4])
    checks = tuple((x, ref(x)) for x in val)

    def packet(c, rich):
        return offer(
            c,
            rich=rich,
            **dict(
                evidence=tuple((x, execute(c, x)) for x in school[:4]),
                explanation=c[0],
                lineage=("baseline",),
            )
            if rich
            else {},
        )

    basic = packet(code, False)
    full = packet(code, True)
    w = factory("recipient", i)
    h = Host()
    assert local(w, h, full, checks)
    snap = w.snapshot()

    def use(actor, host, p, n=32):
        host.grant(actor.name, "answer", binding(p), n)
        return sum(actor.use(host, x) == ref(x) for x in test[:n])

    def job(mode):
        host = Host()
        a = factory("recipient", i)
        c = code
        if mode in ("student", "adaptive", "independent", "random"):
            _, pairs, _, _ = teach(
                mode, pool, ref if mode == "independent" else lambda x: execute(code, x)
            )
            c = reconstruct(pairs)
        if mode == "reject":
            c = opposite(code)
        p = packet(c, mode != "minimal")
        ok = local(a, host, p, checks)
        if not ok:
            return 0
        if mode == "recover":
            a.restore(a.snapshot())
            assert local(a, host, p, checks)
        result = use(a, host, p, 1 if mode in ("rich", "minimal") else 32)
        a.rollback()
        return result

    phases = dict(
        creation=lambda: packet(code, True),
        inspect=lambda: inspect(full, w.dep, w.order),
        baseline=lambda: inspect(basic, w.dep, w.order),
        serialize=lambda: encode(asdict(full)),
        retention=lambda: w.snapshot(),
        restore=lambda: factory("recipient", i).restore(snap),
        validate=lambda: tuple(execute(code, x) == v for x, v in checks),
        central=lambda: sum(execute(code, x) == ref(x) for x in test),
    )
    stage = {}
    for k, f in phases.items():
        start = now()
        for _ in range(64):
            f()
        stage[k] = (now() - start) / 64

    def serve(mode):
        if mode == "central":
            return use(w, h, full)
        if mode == "cache":
            # Same local host, private table for the whole finite function.
            p = binding(full)
            h.grant(w.name, "answer", p, 32)

            def cached(x):
                current, certificate = w.active
                if (
                    not 0 <= x < 128
                    or certificate.status != "validated"
                    or certificate.context != w.context(h)
                    or binding(current) != certificate.passport
                    or p != certificate.passport
                ):
                    return None
                if not h.check(w.name, "answer", p):
                    return None
                return table[x]

            return sum(cached(x) == ref(x) for x in test)
        return job(mode)

    table = [execute(code, x) for x in range(128)]
    return serve, stage


def study():
    grammar()
    names = [
        "minimal",
        "rich",
        "copy",
        "student",
        "adaptive",
        "random",
        "independent",
        "central",
        "cache",
        "reject",
        "recover",
    ]
    try:
        pack = Package()
    except (AttributeError, OSError):
        pack = None
    windows = []
    stages = []
    try:
        for i in range(4):
            jobs = [sample(i * 4 + j) for j in range(4)]
            stages.extend(v for f, v in jobs)
            for name in rng(7800000 + i, "cost").sample(names, len(names)):
                for f, _ in jobs:
                    f(name)
                repeats = 256 if name in ("minimal", "rich", "reject", "cache") else 24

                def run():
                    values = [f(name) for _ in range(repeats) for f, _ in jobs]
                    return [
                        sum(values),
                        sum(
                            v == (1 if name in ("minimal", "rich") else 32)
                            for v in values
                        ),
                    ]

                results, t = measure(pack, run)
                windows.append([name, 4 * repeats, *results, *t])
    finally:
        if pack:
            pack.close()
    summary = {}
    for name in names:
        n, v, w, t, c, e = zip(*(a[1:] for a in windows if a[0] == name))

        def ratio(d):
            return sum(e) / d if None not in e and d else None

        summary[name] = [
            sum(w) * 16 / sum(n),
            sum(t) / sum(n),
            sum(c) / sum(n),
            ratio(sum(n)),
            ratio(sum(w)),
            ratio(sum(v)),
        ]
    return dict(
        windows=windows,
        summary=summary,
        phases={k: median(s[k] for s in stages) for k in stages[0]},
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(study()))
