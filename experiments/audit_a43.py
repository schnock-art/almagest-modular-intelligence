"""Independent finite enumeration and firewall audit."""

import sys, json
from itertools import product
from a43_learn import SPACE, grammar, execute, learn, bit, Claim
from a43_world import world, DOMAINS
from a43_trial import records, start, trial


def reference(d, l, z, j):
    a, b, c, *_ = z
    if l == 0:
        return z[j]
    if l == 1:
        return min(a, b)
    if l == 2:
        return max(a, b)
    if l == 3:
        return (c, b)[a]
    if l == 4:
        return int(a != b)
    if l == 5:
        if d == "garden":
            return int(b and (a or c))
        if d == "network":
            return max(c, min(a, b))
        return int(sum(z[:3]) >= 2)
    if l == 6:
        return sorted(z[:3])[1]
    return sum(z[:4]) % 2


def audit(n):
    key, rows = records(n)
    codes, forms, _ = grammar()
    assert len(forms) == len(set(forms))
    for code, v in zip(codes, forms):
        assert sum(execute(code, x) << x for x in SPACE) == v
    assert learn([(0, 0), (0, 1)]) == 0
    count = 0
    shift = 0
    replayed = 0
    for r in rows:
        s, d, l = r["seed"], r["domain"], r["level"]
        y, order, j = world(s, d, l)
        assert d in DOMAINS
        for z in product(range(2), repeat=7):
            x = sum(v << i for i, v in zip(order, z))
            assert reference(d, l, z, j) == y[x]
        ini, q, p, val, test = start(s, y, order[-1])
        assert len(set([x for x, _ in ini] + q + val + test)) == 128
        assert not set(val) & set(test)
        assert all(bit(x, order[-1]) == y[x] for x in p)
        fresh = trial(s, d, l)
        for z in (r, fresh):
            for m in z["modes"].values():
                m.pop("ns")
                xs = [v[0] for v in m["log"]]
                assert len(xs) == len(set(xs)) and set(xs) <= set(q)
                i = m["index"]
                if i is not None:
                    assert all(execute(codes[i], x) == y[x] for x in val)
            for k in ("good", "bad"):
                if k in z:
                    z[k].pop("ns")
        assert json.loads(json.dumps(fresh)) == r
        replayed += 1
        if l == 7:
            assert not learn(enumerate(y))
            continue
        record = r["modes"]["split"]
        evidence = tuple(ini + [(a[0], a[3]) for a in record["log"]])
        claim = Claim("original", "before", str(s), evidence)
        assert [execute(codes[record["index"]], x) for x in SPACE] == y
        count += 128
        for x in test:
            assert claim.answer(x, "original", "before") == y[x]
            assert claim.answer(x, "reversed", "after") is None
            shift += int(y[x] == 1)
    return dict(
        key=key,
        blocks=replayed,
        forms=len(codes),
        exhaustive=count,
        reversal_errors=shift,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(audit(int(sys.argv[1]))))
