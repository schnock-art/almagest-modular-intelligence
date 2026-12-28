"""Exploratory economics when the output must certify all plausible relay roles."""

import json, statistics
from functools import lru_cache
from dataclasses import replace
from time import perf_counter_ns
from analog import mapping
from analog_world import show, reference, stream
from a42_extra import resolve
from a12 import BENCH
import subprocess


def roles():
    # Four indistinguishable leaf branches plus one relay with two leaves.
    edges = [(0, i, 3) for i in range(1, 6)] + [(5, 6, 3), (5, 7, 1)]
    s = show(edges, 8, stream(999600, "roles"), limit=2)
    t = show(edges, 8, stream(999601, "roles"), True, 2)
    role = next(a for a, b in s.edges() if a != s.root)

    def proof(a, b, i):
        matches, _, cut = mapping(a, b, "whole")
        if cut or not matches:
            raise ValueError("incomplete")
        return frozenset(dict(m)[i] for m in matches)

    lookup = lru_cache(maxsize=4)(proof)

    def direct(a, b, i):
        # Query-specific shortcut under the supplied isomorphism promise.
        def signature(scene, v):
            return sum(x == v for x, y in scene.edges()), sum(
                y == v for x, y in scene.edges()
            )

        code = signature(a, i)
        return frozenset(v for v in range(len(b.values)) if signature(b, v) == code)

    ref = reference(s, t, "whole")
    expected = frozenset(dict(x)[role] for x in ref)
    assert len(expected) == 1
    samples = {}
    for name, f in [("search", proof), ("cached", lookup), ("degree_only", direct)]:
        assert f(s, t, role) == expected
        times = []
        for _ in range(7):
            start = perf_counter_ns()
            for _ in range(64):
                if f(s, t, role) != expected:
                    raise ValueError("role changed")
            times.append((perf_counter_ns() - start) / 64)
        samples[name] = statistics.median(times)
    altered = replace(t, arcs=tuple((a, b, 3) for a, b, c in t.arcs))
    lookup(s, altered, role)
    assert lookup.cache_info().misses == 2
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        answers = [resolve(w, s, role, z)["decision"] for z in (t, altered)]
        assert answers == [1, 2]
        w.stdin.close()
        assert w.wait() == 0
    return dict(
        automorphisms=len(ref),
        possible_roles=len(expected),
        ns=samples,
        updated=answers,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    print(json.dumps(roles(), indent=2))
