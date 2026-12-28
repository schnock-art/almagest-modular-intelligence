"""Frozen CLEVR annotation-only test and separate crosswake diagnostic."""

from k1_core import setup, np, rng, learn, fit, apply, relative, score, digest, encode
from k1_port import adapter, relative_head
from collections import Counter
import json


def external():
    import b1

    b1.prepare("clevr")
    by = b1.groups("clevr", "val")
    old = set()
    for tier in ("regression", "milestone"):
        old.update(b1.choose("clevr", tier, b1.registry("clevr"), by, set())[0])
    for key, n in [
        (98410, 192),
        ("a4", 256),
        ("a41", 320),
        ("e42", 80),
        ("L12", 703),
        ("L21", 2048),
        ("L22", 768),
    ]:
        old.update(
            sorted(
                by.keys() - old,
                key=lambda k: digest(
                    encode(["clevr", key, k] if key == 98410 else [key, k])
                ),
            )[:n]
        )
    if len(old) != 4655:
        raise ValueError("retirement")
    keys = sorted(by.keys() - old, key=lambda k: digest(encode(["K1", k])))[:256]
    assert len(keys) == 256 and not old.intersection(keys)
    data = []
    for key in keys:
        objects = by[key][0][0]["objects"]
        data.append(
            [
                sum(o[k] == v for o in objects)
                for k, v in [
                    ("shape", "cube"),
                    ("shape", "sphere"),
                    ("size", "large"),
                    ("material", "metal"),
                ]
            ]
        )
    x = np.array(data, dtype=float)
    return x, x[:, 0] > x[:, 1]


def evaluate(a, b, x, y, u, v, p, q, truth):
    ca = a(p[:64])
    cb = b(p[:64])
    donor = fit(a(x), y)
    local = fit(b(u), v)
    h = relative_head(a(x), y, ca)
    z = b(q)
    methods = dict(
        native=apply(local, z),
        donor=apply(donor, a(q)),
        anchor=apply(h, relative(z, cb)),
    )
    if z.shape[1] == ca.shape[1]:
        methods["raw"] = apply(donor, z)
    for name in ("linear", "ridge"):
        methods[name] = apply(donor, apply(adapter(ca, cb, name), z))
    return {k: score(pred[:, 0], truth) for k, pred in methods.items()}


def average(rows):
    return {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}


def graphs(seed, role, count, family=None):
    from analog_world import grow, stream

    r = stream(seed, role)
    rows = []
    for _ in range(count):
        edges = grow(family or r.choice(["grove", "pipeline"]), 7, r)
        c = Counter(i for i, j, h in edges)
        rows.append(
            [
                c[0],
                *sorted([c[i] for i in range(1, 7)], reverse=True)[:4],
                sum(h for i, j, h in edges) / len(edges),
            ]
        )
    x = np.array(rows, dtype=float)
    return x, (x[:, 0:1] > 1)


def crosswake(seed):
    a = learn(graphs(seed, "school-a", 512, "grove")[0], rng(seed, "a"))
    b = learn(graphs(seed, "school-b", 512, "pipeline")[0], rng(seed, "b"))
    x, y = graphs(seed, "donor", 384, "grove")
    u, v = graphs(seed, "local", 384, "pipeline")
    p, _ = graphs(seed, "pool", 64)
    result = {}
    for family in [None, "transit"]:
        q, labels = graphs(seed, "test", 256, family)
        result[family or "mixed"] = dict(
            evaluate(a, b, x, y, u, v, p, q, labels[:, 0]),
            positive=float(labels.mean()),
            direct=score(q[:, 0] - 1, labels[:, 0]),
        )
    return result


def main():
    q, y = external()
    res = dict(
        clevr=dict(
            groups=len(q), positive=int(y.sum()), direct=score(q[:, 0] - q[:, 1], y)
        )
    )
    for d in (16, 32):
        res["clevr"][str(d)] = average(
            [
                evaluate(*setup("counts", seed, d), q, y)
                for seed in range(1400000, 1400008)
            ]
        )
    rows = [crosswake(s) for s in range(1500000, 1500016)]
    res["graph"] = {key: average([x[key] for x in rows]) for key in rows[0]}
    # Same degree summary and average strength, different root accessibility.
    from analog import Scene
    from analog_world import direct

    edges = [(0, 1, 1), (0, 2, 1), (1, 3, 3), (2, 4, 3), (3, 5, 3), (4, 6, 3)]
    swap = [(i, j, h) for (i, j, _), h in zip(edges, [3, 3, 1, 1, 3, 3])]
    res["collision"] = [
        direct(Scene(0, (0,) * 7, tuple(e), limit=2), "spread") for e in [edges, swap]
    ]
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
