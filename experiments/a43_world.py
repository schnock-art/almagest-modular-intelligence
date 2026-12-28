"""Evaluator-only synthetic treatments. Observers see only unordered interventions and binary outcomes."""

from math import dist
from f12_core import points, rng
from a43_learn import bit, SPACE

DOMAINS = ("garden", "network", "allocation")


def garden(z):
    five, inset, broad, warm, linked, paired, tag = z
    n = 5 if five else 6
    pts = points(n, (0.5 if inset else 0.82, 0.5, 0.63 if broad else 0.24, 0.5))
    mean_x = sum(x for x, y in pts) / n
    return (
        len(pts) == 5,
        abs(mean_x - 128) < 25,
        dist(pts[0], (mean_x, 128)) >= 60,
        warm,
        linked,
        paired,
        tag,
    )


def graph(z):
    # Actual directed edges and route capacities.
    a, b, c, d, e, f, tag = z
    edges = [(0, 1, 2) if a else (1, 0, 2), (1, 2, 2 if b else 1)]
    if c:
        edges.append((0, 2, 2))
    if d:
        edges.append((2, 3, 2))
    if e:
        edges.append((3, 0, 2))
    if f:
        edges.append((0, 4, 2))
    return edges, tag


def allocation(z):
    a, b, c, d, e, f, tag = z
    paid = [3 if a else 1, 4 if b else 1, 2 if c else 0]
    return paid, 6 if d else 4, 2 if e else 1, 3 if f else 1, tag


def measured(domain, z):
    if domain == "garden":
        return tuple(map(int, garden(z)))
    if domain == "network":
        edges, tag = graph(z)
        return tuple(
            map(
                int,
                [
                    (a, b, 2) in edges
                    for a, b in ((0, 1), (1, 2), (0, 2), (2, 3), (3, 0), (0, 4))
                ]
                + [tag],
            )
        )
    if domain != "allocation":
        raise ValueError("domain")
    (x, y, w), limit, rate, k, tag = allocation(z)
    return tuple(map(int, (x >= 2, y >= 3, w > 0, limit >= 5, rate > 1, k >= 2, tag)))


def outcome(domain, level, z, j):
    a, b, c, d, e, f, g = measured(domain, z)
    if level == 0:
        return (a, b, c, d, e, f)[j]
    if level == 1:
        return a and b
    if level == 2:
        return a or b
    if level == 3:
        return b if a else c
    if level == 4:
        return int(a + b == 1)
    if level == 5:
        if domain == "garden":
            pts = points(
                5 if a else 6, (0.5 if b else 0.82, 0.5, 0.63 if c else 0.24, 0.5)
            )
            return int(
                abs(sum(x for x, y in pts) / len(pts) - 128) < 25
                and dist(pts[0], pts[1]) >= 47
            )
        if domain == "network":
            seen = {0}
            for _ in range(5):
                seen.update([v for u, v, k in graph(z)[0] if u in seen and k >= 2])
            return int(2 in seen)
        paid, *_ = allocation(z)
        return int(sum(paid) >= 6)
    if level == 6:
        return int(a + b + c >= 2)
    if level == 7:
        return int((a + b + c + d) % 2 == 1)
    raise ValueError("level")


def world(seed, domain, level):
    s = rng(seed, "private")
    order = s.sample(range(7), 7)
    j = s.randrange(6)

    def z(x):
        return tuple(bit(x, i) for i in order)

    truth = [outcome(domain, level, z(x), j) for x in SPACE]
    assert set(truth) == {0, 1}
    return truth, order, j


def population(seed, truth, decoy):
    s = rng(seed, "split")
    xs = s.sample(SPACE, 128)
    q, val, test = xs[:80], xs[80:96], xs[96:]
    biased = [x for x in q if bit(x, decoy) == truth[x]]
    pos = next(x for x in biased if truth[x])
    neg = next(x for x in biased if not truth[x])
    start = [pos, neg] + [x for x in biased if x not in (pos, neg)][:2]
    return (
        start,
        [x for x in q if x not in start],
        [x for x in biased if x not in start],
        val,
        test,
    )
