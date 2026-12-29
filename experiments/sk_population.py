"""Full cost of independent versus taught recognition. No external action."""

import json, sys
from a43_cost import Package, measure
from sk_class import teach, rng, SPACE, bit, grammar
from sk_port import offer, Host, factory, binding, local
from f12_core import inspect, draw, raster
from m314_store import BASE, signature, encode, read, save, exclusive, digest

SIZES = (1, 2, 4, 8, 16, 32, 64)


def family(seed, pack):
    order = rng(seed, "slots").sample(range(7), 7)
    states = rng(seed, "states").sample(SPACE, 128)
    pool, val, test = states[:56], states[56:72], states[72:104]

    def acquire(j, teacher=None):
        name = "local" + str(j)
        w = factory(name, j)
        h = Host()
        queue = rng(seed, "class", j).sample(pool, len(pool))
        phase = rng(seed, "view", j).random()

        def observe(x):
            a, b, c, d, e, f, g = [bit(x, k) for k in order]
            img = draw(
                5 if a else 6,
                (
                    0.5 if b else 0.81,
                    0.5,
                    0.6 if c else 0.15,
                    ((8 * d + 4 * e + 2 * f + g) / 16 + phase) % 1,
                ),
            )
            return int(inspect(raster(img), 5)[0])

        if teacher is None:
            code, pairs, _, _ = teach("independent", queue, observe, 56)
            if code is None:
                return None, 0, len(pairs)
            p = offer(code, name, disclosure="share")
        else:
            donor, host = teacher
            host.grant(donor.name, "teach", binding(donor.active[0]), 1)
            lesson = donor.use(host, op="teach")
            assert lesson is not None
            # Copy fields at the passive boundary.
            p = offer(
                lesson.code,
                lesson.origin,
                lineage=lesson.lineage,
                disclosure=lesson.disclosure,
            )
            assert binding(lesson) == binding(p)
            pairs = []
        checks = tuple((x, observe(x)) for x in val)
        if not local(w, h, p, checks):
            return None, 0, len(pairs) + 16
        h.grant(name, "answer", binding(p), 32)
        successes = sum(
            w.use(h, x) == int(all(bit(x, k) for k in order[:3])) for x in test
        )
        return (w, h), successes, len(pairs) + 16

    (source, hits, k), setup = measure(pack, lambda: acquire(0))
    if source is None:
        raise ValueError("teacher rejected")
    rows = []
    for j in range(1, 65):
        row = {}
        for m in rng(seed, "order", j).sample(["taught", "fresh"], 2):
            (student, correct, calls), cost = measure(
                pack, lambda: acquire(j, source if m == "taught" else None)
            )
            row[m] = [int(student is not None), correct, calls, *cost]
        rows.append(row)
    return dict(seed=seed, source=[hits, k, *setup], rows=rows)


def populations(n, run=False):
    if not __debug__ or type(n) != int or not 1 <= n <= 99999:
        raise ValueError("run")
    root = BASE / "sk-pop" / str(n)
    key = digest(
        encode(
            signature(
                [
                    "experiments/" + v + ".py"
                    for v in (
                        "sk_population",
                        "sk_port",
                        "sk_class",
                        "f12_core",
                        "a43_learn",
                        "a43_cost",
                        "o1_art",
                        "b31_world",
                    )
                ]
                + ["docs/sk-protocol.md"]
            )
        )
    )
    grammar()
    try:
        p = Package() if run else None
    except (AttributeError, OSError):
        p = None
    allrows = []
    try:
        with exclusive(root / "lock"):
            for i in range(8):
                file = root / f"{i}.bin"
                tag = key + str(i)
                if run and not file.exists():
                    save(file, tag, family(7200000 + i, p))
                allrows.append(read(file, tag))
    finally:
        if p:
            p.close()
    return key, allrows


def review(n):
    key, data = populations(n)

    def sums(vs):
        return [sum(t) if None not in t else None for t in zip(*vs)]

    curves = []
    cross = []
    for d in data:
        totals = []
        first = None
        for k in SIZES:
            a, b = [
                sums([r[route] for r in d["rows"][:k]]) for route in ("taught", "fresh")
            ]
            duration = a[3] + d["source"][2]
            if (
                first is None
                and duration < b[3]
                and abs(a[1] - b[1]) <= 0.03 * 32 * k
                and abs(a[0] - b[0]) <= 0.03 * k
            ):
                first = k
            totals.append([a, b])
        curves.append(totals)
        cross.append(first)
    return dict(
        key=key,
        source=sums([d["source"] for d in data]),
        cross=cross,
        curve={
            k: [sums([c[i][m] for c in curves]) for m in (0, 1)]
            for i, k in enumerate(SIZES)
        },
    )


if __name__ == "__main__":
    n = int(sys.argv[1])
    if sys.argv[2] == "run":
        populations(n, True)
    print(json.dumps(review(n)))
