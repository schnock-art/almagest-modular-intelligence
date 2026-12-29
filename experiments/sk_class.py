"""Teaching channels. Only a bounded query interface supplies answers."""

from a43_learn import grammar, first, bit, choose, learn, update, execute, SPACE
from f12_core import rng

FAMILIES = ("if", "vote", "bypass", "gate")


def problem(seed, family):
    s = rng(seed, "specification")
    args = tuple((i, bool(s.getrandbits(1))) for i in s.sample(range(7), 3))
    code = (family, args)

    def reference(x):
        a, b, c = [int(bool(x & (1 << i)) != neg) for i, neg in args]
        return {
            "if": (c, b)[a],
            "vote": sorted((a, b, c))[1],
            "bypass": max(a, min(b, c)),
            "gate": min(a, max(b, c)),
        }[family]

    xs = rng(seed, "partition").sample(SPACE, 128)
    school, pool, validation, test = xs[:24], xs[24:80], xs[80:96], xs[96:]
    assert all(execute(code, x) == reference(x) for x in school)
    return code, reference, school, pool, validation, test


def teach(mode, queue, ask, cap=16, prior=()):
    codes, forms, columns = grammar()
    m = learn(prior)
    q = list(queue)
    pairs = []
    calls = 0
    bank = {}

    def label(x):
        nonlocal calls
        if x not in bank:
            bank[x] = ask(x)
            calls += 1
        return bank[x]

    for _ in range(cap):
        if m.bit_count() <= 1 or not q:
            break
        if mode == "positive":
            options = [x for x in q if label(x)]
            if not options:
                break
            x = options[0]
        elif mode == "contrast":
            options = [x for x in q if label(x) == int(len(pairs) % 2 == 0)]
            if not options:
                options = q
            x = (
                min(options, key=lambda v: (v ^ pairs[-1][0]).bit_count())
                if len(pairs) % 2
                else options[0]
            )
        elif mode == "diverse" and pairs:
            x = max(q, key=lambda v: min((v ^ u).bit_count() for u, _ in pairs))
        elif mode == "correct":
            v = forms[first(m)]
            x = next((x for x in q if label(x) != bit(v, x)), q[0])
        elif mode == "adaptive":

            def eliminated(v):
                yes = columns[v] & m
                return m.bit_count() - yes.bit_count() if label(v) else yes.bit_count()

            x = max(q, key=eliminated)
        elif mode in ("student", "independent"):
            x = choose(m, q, 0, "split")
        elif mode in ("random", "diverse"):
            x = q[0]
        else:
            raise ValueError("channel")
        q.remove(x)
        y = label(x)
        m = update(m, x, y)
        pairs.append((x, y))
    return (codes[first(m)] if m else None), pairs, calls, m.bit_count()


def counts(code, ref, test):
    if code is None:
        return [0, 0, 0, 0]
    pairs = [(execute(code, x), ref(x)) for x in test]
    return [
        len(test),
        sum(a == b for a, b in pairs),
        pairs.count((1, 0)),
        pairs.count((0, 1)),
    ]
