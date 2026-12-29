"""Exploratory K1 controls for a binary input port. No adapter receives answer labels."""

import json
from k1_core import np, relative, apply
from k1_port import adapter
from sk_class import problem, FAMILIES, rng, bit, execute


def vector(states):
    return np.array([[2 * bit(x, i) - 1 for i in range(7)] for x in states], float)


def decode(a):
    return [sum(int(y > 0) << i for i, y in enumerate(row)) for row in a]


def evaluate():
    report = {}
    for budget in (4, 8, 16, 32, 56):
        for i in range(96):
            seed = 7900000 + i
            code, reference, _, pool, val, test = problem(seed, FAMILIES[i // 24])
            s = rng(seed, "receiver")
            perm = s.sample(range(7), 7)
            flip = np.array([s.choice([-1, 1]) for _ in perm])
            for missing in (False, True):

                def target(x):
                    z = vector(x)[:, perm] * flip
                    if missing:
                        z[:, perm.index(code[1][0][0])] = 0
                    return z

                ca, cb = vector(pool[:budget]), target(pool[:budget])
                q = target(val + test)
                maps = {"raw": q, "known": (q * flip)[:, np.argsort(perm)]}
                for kind in ("linear", "ridge"):
                    maps[kind] = apply(adapter(ca, cb, kind), q)
                maps["cosine"] = apply(
                    adapter(ca, relative(cb, cb), "ridge"), relative(q, cb)
                )
                for name, z in maps.items():
                    ids = decode(z)
                    # Validate the complete pipeline, including conversion, against local labels.
                    checks = [
                        execute(code, x) == reference(t) for x, t in zip(ids[:16], val)
                    ]
                    num = sum(
                        execute(code, x) == reference(t) for x, t in zip(ids[16:], test)
                    )
                    vals = report.setdefault(f"{missing}-{budget}-{name}", [0, 0, 0, 0])
                    vals[0] += num
                    vals[1] += int(all(checks))
                    vals[2] += int(all(checks) and num != 32)
                    vals[3] += sum(a == b for a, b in zip(ids[16:], test))
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate()))
