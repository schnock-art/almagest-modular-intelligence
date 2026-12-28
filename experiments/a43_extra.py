"""Post-registration attacks on scope, memory, role alignment and validation."""

import json, sys
from statistics import mean
from time import perf_counter_ns as now
from k1_core import setup, apply, sample, rng as krng, fit, np
from k1_port import adapter
from a43_learn import execute, first, bit, grammar, SPACE, learn, choose, update
from a43_trial import records, start, search, verified
from a43_world import world, rng, DOMAINS
from analog import Scene, mapping
from m314_store import encode


def connection(seed):
    # Frozen K1 ridge adapter. Switches change correspondence, signs, information, distribution.
    a, b, x, y, u, v, p = setup("meter", seed)
    d = fit(a(x), y)
    ca, cb = a(p[:64]), b(p[:64])
    maps = [adapter(ca, c, "ridge") for c in (cb, cb[::-1])]

    def success(x, lab, i):
        q = x.copy()
        if bit(i, 1):
            q[:, 0] = 0
        if bit(i, 2):
            q *= 2
        z = b(q)
        if bit(i, 3):
            z = z[:, ::-1]
        if bit(i, 4):
            z = -z
        pred = apply(d, apply(maps[bit(i, 0)], z))[:, 0]
        return int(np.mean((pred > 0) == lab[:, 0]) >= 0.85)

    def labels(role):
        x, y = sample("meter", krng(seed, role), 256)
        return [success(x, y, i) for i in SPACE]

    y = labels("decision")
    other = labels("independent")
    # Full-table identification, no solver installation.
    m = learn(enumerate(y))
    return [
        sum(y),
        sum(other),
        sum(a != b for a, b in zip(y, other)),
        int(bool(m)),
        int(bool(m) and y == other),
    ]


def memory(seed, domain):
    # A changed service objective adds a precondition. Preserve earlier scope.
    y, order, _ = world(seed, domain, 2)
    ini, q, _, val, test = start(seed, y, order[-1])
    m, log = search(ini, q, y.__getitem__, "split")
    code = grammar()[0][first(m)]
    evidence = ini + [(r[0], r[3]) for r in log]
    pos = [v for v in evidence if v[1]]
    neg = [v for v in evidence if not v[1]]
    z = [int(y[x] and bit(x, order[2])) for x in SPACE]
    items = dict(
        all=evidence,
        success=pos,
        rule=code,
        support=[code, pos],
        counter=[code, neg],
        scope=["old", code],
        procedure=["old", code, "split", 48],
    )
    out = {}
    for name, obj in items.items():
        t = now()
        blob = encode(obj)
        save_ns = now() - t
        t = now()
        for _ in range(64):
            decoded = json.loads(blob)
        load_ns = (now() - t) / 64
        if name in ("all", "success"):
            table = dict(decoded)
            pred = [table.get(x) for x in test]
        elif name in ("scope", "procedure"):
            pred = [None] * len(test)
        else:
            stored = decoded if name == "rule" else decoded[0]
            pred = [execute(stored, x) for x in test]
        out[name] = [
            len(blob),
            save_ns,
            load_ns,
            sum(a is not None for a in pred),
            sum(a is not None and a != z[x] for a, x in zip(pred, test)),
        ]
    # Replay stored probes in the new world. No stale labels migrate.
    fresh = [(x, z[x]) for x, _ in evidence]
    m2, tr = search(
        fresh, [x for x in q if x not in dict(fresh)], z.__getitem__, "split"
    )
    idx = verified(m2, z, val)
    assert all(execute(code, x) == y[x] for x in SPACE)
    out["revision"] = [
        len(fresh) + len(tr) + len(val),
        int(idx is not None),
        sum(execute(grammar()[0][idx], x) != z[x] for x in test)
        if idx is not None
        else 0,
        sum(a != b for (_, a), (_, b) in zip(evidence, fresh)),
    ]
    return out


def correspond(seed):
    # Learn mapping from a supplied chain, then challenge with semantic drift.
    a, b = [rng(seed, r).sample(range(7), 7) for r in ("s", "t")]

    def scene(ids):
        return Scene(ids[0], (1,) * 7, tuple((i, j, 1) for i, j in zip(ids, ids[1:])))

    hits, _, cut = mapping(scene(a), scene(b), "whole")
    assert not cut and len(hits) == 1
    f = dict(hits[0])
    y = [int(sum(bit(x, i) for i in a[:3]) >= 2) for x in SPACE]
    code = grammar()[0][first(learn(enumerate(y)))]
    mapped = (code[0], [(f[i], v) for i, v in code[1]])
    return [
        sum(
            execute(mapped, x) != int(sum(bit(x, i) for i in roles) >= 2) for x in SPACE
        )
        for roles in (b[:3], b[1:4])
    ]


def counter(r):
    initial = r["initial"]
    s = r["seed"]
    d = r["domain"]
    l = r["level"]
    y, o, _ = world(s, d, l)
    _, q, _, val, test = start(s, y, o[-1])
    codes, forms, _ = grammar()
    m = learn(initial)
    base = forms[first(m)]
    hidden = [x for x in q if bit(base, x) != y[x]]
    anchor = initial[0][0]
    smallest = min(((x ^ anchor).bit_count() for x in hidden), default=None)
    stats = {}
    for mode, data in r["modes"].items():
        found = next(
            (
                (j + 1, (x ^ anchor).bit_count())
                for j, (x, *_) in enumerate(data["log"])
                if x in hidden
            ),
            None,
        )
        stats[mode] = found
    # New environment flips exactly one formerly positive answer after discovery.
    rare = [x for x in SPACE if y[x]]
    return (
        stats,
        smallest,
        [len(rare), sum(x in val for x in rare), sum(x in test for x in rare)],
    )


def goal(seed):
    # Compare global balance and reducing uncertainty for one prespecified held-out goal.
    y, roles, _ = world(seed, "network", 5)
    ini, q, _, _, test = start(seed, y, roles[-1])
    h = test[0]
    m0 = learn(ini)
    out = []
    for mode in ("split", "goal"):
        m = m0
        left = q.copy()
        cost = 0
        t = now()
        while True:
            mask = grammar()[2][h]
            yes = m & mask
            no = m & ~mask
            if not yes or not no:
                break
            if not left:
                raise ValueError("incomplete")
            if mode == "split":
                x = choose(m, left, ini[0][0], mode)
            else:

                def value(x):
                    c = grammar()[2][x]
                    a = (yes & c).bit_count()
                    b = (no & c).bit_count()
                    return a * (no.bit_count() - b) + b * (yes.bit_count() - a)

                x = max(left, key=value)
            left.remove(x)
            m = update(m, x, y[x])
            cost += 1
        assert int(bool(yes)) == y[h]
        out.append([cost, now() - t])
    return out


def study(n):
    _, rows = records(n)
    controls = [counter(r) for r in rows if r["level"] < 7]
    policies = {}
    for op in controls[0][0]:
        hits = [(v[op], k) for v, k, _ in controls if v[op]]
        policies[op] = [
            len(hits),
            mean(x[0] for x, k in hits),
            sum(x[1] == k for x, k in hits),
        ]
    tests = [memory(4000000 + j, DOMAINS[j % 3]) for j in range(48)]
    return dict(
        search=policies,
        available=sum(k is not None for _, k, _ in controls),
        rare=np.sum([z for _, _, z in controls], axis=0).tolist(),
        memory={k: np.mean([v[k] for v in tests], axis=0).tolist() for k in tests[0]},
        mapping=np.sum([correspond(4100000 + i) for i in range(32)], axis=0).tolist(),
        k1=np.sum([connection(4200000 + i) for i in range(12)], axis=0).tolist(),
        goal=np.mean([goal(4300000 + i) for i in range(48)], axis=0).tolist(),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(study(int(sys.argv[1]))))
