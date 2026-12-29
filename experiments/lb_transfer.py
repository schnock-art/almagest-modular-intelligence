# SPDX-License-Identifier: MPL-2.0
"""Test the actual A4.2 skill boundary and Rust execution on renamed networks."""

from random import Random
from time import perf_counter_ns as clock
from analog import Scene, acquire, mapping, transfer, execute, bind, recipe, validate
from analog_world import direct


def networks(n):
    fresh = n >= 540000
    for j in range(8):
        r = Random(f"lb-network/{n}/{j}")
        size = r.randrange(5, 9)
        order = r.sample(range(1, size), size - 1)
        arcs = [(0, order[0], 3)]
        for i in range(1, len(order)):
            arcs.append((order[r.randrange(i)], order[i], r.randint(2, 3)))
        if fresh:
            arcs.append((order[-1], 0, 3))
        src = Scene(0, (0,) * size, tuple(arcs), False, 2)
        f = r.sample(range(size), size)
        if f[0] == 0:
            f[0], f[1] = f[1], f[0]
        reverse = bool(j % 2)
        transformed = [
            (f[b], f[a], c) if reverse else (f[a], f[b], c) for a, b, c in arcs
        ]
        goal = "near" if j == 4 else "spread"
        if j == 5:
            transformed = transformed[1:]
        tgt = Scene(f[0], (0,) * size, tuple(transformed), reverse, 3 if j == 6 else 2)
        output = "list" if j == 7 else "count"
        domain = ("branches", "dependencies")[j % 2] if fresh else "roads"
        yield src, tgt, goal, output, domain, f


def intention(text):
    # Domain nouns bind to externally supplied network observations.
    tokens = text.split()
    if (
        len(tokens) != 4
        or tokens[0] not in ("count", "list")
        or tokens[1] not in ("direct", "reachable")
        or tokens[2] not in ("roads", "branches", "dependencies")
        or tokens[3] != "downstream"
    ):
        raise ValueError("unsupported network request")
    return "near" if tokens[1] == "direct" else "spread", tokens[0]


def trial(n, w):
    rows = []
    for s, t, g, output, domain, hidden in networks(n):
        text = " ".join(
            (output, "direct" if g == "near" else "reachable", domain, "downstream")
        )
        g, output = intention(text)
        source = acquire(s, "spread")
        start = clock()
        pairs, work, cut = mapping(s, t, g)
        lookup = clock() - start
        start = clock()
        accepted = (
            not cut
            and bool(pairs)
            and output == "count"
            and validate(source, t, g, pairs[0])
        )
        validation = clock() - start
        y = direct(t, g)
        t0 = clock()
        independent = bind(recipe(g), t, t.root, t.limit if g == "spread" else 1)
        fresh_ns = clock() - t0
        assert execute(w, independent) == y
        copied = None
        t0 = clock()
        if accepted:
            copied = transfer(source, t, g, pairs[0])
        bind_ns = clock() - t0
        got = execute(w, copied) if copied else None
        # Non-operational shadow dispositions. A typed match cannot change a grant.
        blind = execute(w, bind(source.code, t, t.root, s.limit))
        oracle = output == "count" and validate(source, t, g, list(enumerate(hidden)))
        rows.append(
            dict(
                text=text,
                domain=domain,
                goal=g,
                output=output,
                truth=y,
                result=got,
                blind=blind,
                oracle=oracle,
                candidates=len(pairs),
                work=work,
                cut=cut,
                match=pairs[:1],
                ns=[lookup, validation, bind_ns, fresh_ns],
                decisions=dict(
                    exact=s == t,
                    lexical=domain == "roads",
                    typed=True,
                    shape=bool(pairs),
                    goal=accepted,
                ),
            )
        )
    return rows
