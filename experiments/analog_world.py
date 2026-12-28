"""Synthetic laboratories and an exhaustive evaluator isolated from ranking."""

from itertools import permutations

from b31_world import stream
from analog import Scene, acquire


def grow(family, n, r):
    if family == "grove":
        # Branching with preferential attachment to existing branches.
        edges = [(0, 1)]
        for i in range(2, n):
            edges.append((r.choice(list(range(i)) + [u for u, _ in edges]), i))
    elif family == "pipeline":
        # Each computation depends on one or two earlier results.
        edges = [
            (u, i)
            for i in range(1, n)
            for u in r.sample(range(i), r.randint(1, min(2, i)))
        ]
    elif family == "transit":
        # Stops on a circulation with optional express links.
        edges = [(i, (i + 1) % n) for i in range(n)] + [
            (i, (i + 2) % n) for i in range(n) if r.random() < 0.25
        ]
    elif family == "fork":
        edges = [(0, i) for i in range(1, n)]
    else:
        raise ValueError("family")
    return [(u, v, r.randint(1, 3)) for u, v in edges]


def show(edges, n, r, reverse=False, limit=1):
    p = r.sample(range(n), n)
    arcs = [(p[v], p[u], c) if reverse else (p[u], p[v], c) for u, v, c in edges]
    r.shuffle(arcs)
    return Scene(p[0], tuple(r.randrange(10) for _ in p), tuple(arcs), reverse, limit)


def paired(seed, family):
    n = 5 + seed % 2
    edges = grow(family, n, stream(seed, "design"))
    a = show(edges, n, stream(seed, "left"))
    b = show(edges, n, stream(seed, "right"), bool(seed % 2))
    extra = show(edges + [(n, n + 1, 2)], n + 2, stream(seed, "partial"), True)
    return a, b, extra


def wake(seed, family, mode, size=12):
    r = stream(seed, "target")
    g = "near" if mode == 0 else "spread"
    n = r.randint(4, 6)
    t = show(
        grow(family, n, r),
        n,
        stream(seed, "presentation"),
        r.choice([False, True]),
        3 if mode == 2 else 1,
    )
    bank = []
    origins = []
    for j in range(size):
        r = stream(seed, f"library-{j}")
        origin = r.choice([x for x in ("grove", "pipeline", "transit") if x != family])
        count = r.randint(4, 6)
        s = show(
            grow(origin, count, r),
            count,
            stream(seed, f"private-{j}"),
            r.choice([False, True]),
        )
        bank.append(acquire(s, r.choice(["near", "spread"])))
        origins.append(origin)
    return bank, t, g, origins


def sensitive(seed):
    # One bridge is too narrow. Independent of drawing order.
    r = stream(seed, "bridge")
    n = r.randint(4, 6)
    edges = [(i, i + 1, 1 if i == 1 else 3) for i in range(n - 1)]
    s = show(edges, n, stream(seed, "first"))
    t = show(edges, n, stream(seed, "second"), False, 2)
    return s, t


def direct(t, g):
    # Independent Boolean adjacency powers, positive lengths only.
    n = len(t.values)
    m = [[False] * n for _ in range(n)]
    for a, b, c in t.arcs:
        if t.reverse:
            a, b = b, a
        if g == "near" or c >= t.limit:
            m[a][b] = True
    if g == "spread":
        for k in range(n):
            for i in range(n):
                if m[i][k]:
                    for j in range(n):
                        m[i][j] |= m[k][j]
    return sum(m[t.root])


def reference(s, t, g):
    def project(z):
        e = {
            (b, a) if z.reverse else (a, b)
            for a, b, c in z.arcs
            if g != "spread" or c >= z.limit
        }
        if g == "near":
            e = {(a, b) for a, b in e if a == z.root}
        ids = set(range(len(z.values))) if g == "whole" else {z.root}
        for _ in z.values:
            for a, b in e:
                if a in ids or b in ids:
                    ids.update((a, b))
        return sorted(ids - {z.root}), {(a, b) for a, b in e if a in ids}

    u, x = project(s)
    v, y = project(t)
    if len(u) != len(v) or len(x) != len(y):
        return set()
    hits = set()
    for p in permutations(v):
        m = dict(zip(u, p))
        m[s.root] = t.root
        if {(m[a], m[b]) for a, b in x} == y:
            hits.add(tuple(sorted(m.items())))
    return hits
