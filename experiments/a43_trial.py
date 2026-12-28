"""Experiment controller. Freeze all traces before scoring against protected answers."""

from time import perf_counter_ns as clock
from m314_store import BASE, exclusive, digest, encode, signature, save, read
from a43_learn import (
    SPACE,
    bit,
    grammar,
    learn,
    update,
    choose,
    first,
    dependence,
    prediction,
    execute,
)
from a43_world import world, DOMAINS, population, rng

MODES = "split passive random single systematic pair challenge boundary cheap".split()


def search(initial, available, ask, mode, limit=48):
    # Only this function can propose queries. No task metadata or protected states.
    _, forms, _ = grammar()
    anchor = initial[0][0]
    q = list(available)
    if mode == "single":
        q = [x for x in q if (x ^ anchor).bit_count() == 1]
    if mode == "systematic":
        q.sort(key=lambda x: (x ^ anchor).bit_count())
    m = learn(initial)
    log = []
    for _ in range(limit):
        if not q or m.bit_count() <= 1:
            break
        x = (
            q[0]
            if mode in ("random", "single", "passive", "systematic")
            else choose(m, q, anchor, mode)
        )
        q.remove(x)
        i = first(m)
        guess = bit(forms[i], x)
        y = ask(x)
        m = update(m, x, y)
        log.append([x, i, guess, y, m.bit_count(), anchor ^ x])
    return m, log


def mask_at(initial, log, k):
    return learn(initial + [(x, y) for x, _, _, y, *_ in log[:k]])


def verified(m, truth, val):
    if m.bit_count() != 1:
        return None
    code = grammar()[0][first(m)]
    checks = [execute(code, x) == truth[x] for x in val]
    return first(m) if all(checks) else None


def score(i, truth, test):
    if i is None:
        return [0, 0, 0, 0]
    pairs = [(bit(grammar()[1][i], x), truth[x]) for x in test]
    return [
        len(test),
        sum(a == b for a, b in pairs),
        pairs.count((1, 0)),
        sum(a for a, b in pairs),
    ]


def start(seed, truth, decoy):
    ini, q, p, v, t = population(seed, truth, decoy)
    return [(x, truth[x]) for x in ini], q, p, v, t


def threshold(seed, domain):
    s = rng(seed, "numeric")
    scale = (100, 50, 20)[DOMAINS.index(domain)]
    upper = scale * s.uniform(0.2, 0.8)
    results = []
    for b in (True, False):
        lo, hi = 0, scale
        for _ in range(7):
            x = (lo + hi) / 2 if b else scale * s.random()
            if x <= upper:
                lo = max(x, lo)
            else:
                hi = min(x, hi)
        results.append(abs((lo + hi) / 2 - upper) / scale)
    return results


def transfer(seed, domain, order, source, level):
    other = DOMAINS[(DOMAINS.index(domain) + 1) % 3]
    y, roles, _ = world(seed, other, level)
    ini, q, _, val, test = start(seed, y, roles[-1])
    t = clock()
    candidate = None
    if source is not None:
        op, args = grammar()[0][source]
        code = (op, [(roles[order.index(i)], flip) for i, flip in args])
        checks = [execute(code, x) == y[x] for x in val]
        if all(checks):
            candidate = grammar()[1].index(sum(execute(code, x) << x for x in SPACE))
    cost = clock() - t
    t = clock()
    m, log = search(ini, q, y.__getitem__, "split")
    fresh = verified(m, y, val)
    fresh_ns = clock() - t
    n = 4 + len(log) + 16
    return dict(
        mapped=candidate,
        fresh=fresh,
        counts=[16 if candidate is not None else n, n],
        ns=[cost + (fresh_ns if candidate is None else 0), fresh_ns],
        scores=[
            score(candidate if candidate is not None else fresh, y, test),
            score(fresh, y, test),
        ],
        trail=log,
    )


def trial(seed, d, l):
    y, order, j = world(seed, d, l)
    ini, q, p, val, test = start(seed, y, order[-1])
    target = sum(v << x for x, v in enumerate(y))
    _, forms, _ = grammar()
    modes = {}

    def oracle(x):
        assert x in q
        return y[x]

    for mode in MODES:
        t = clock()
        m, log = search(ini, p if mode == "passive" else q, oracle, mode)
        ns = clock() - t
        one = first(m) if m.bit_count() == 1 else None
        final = verified(m, y, val)

        def exact(k):
            a = mask_at(ini, log, k)
            return a.bit_count() == 1 and forms[first(a)] == target

        a = mask_at(ini, log, min(16, len(p)))
        modes[mode] = dict(
            log=log,
            ns=ns,
            used=4 + len(log),
            remaining=m.bit_count(),
            exact7=exact(7),
            exact16=exact(16),
            influence=bool(a and dependence(forms[first(a)]) == dependence(target)),
            forced=score(first(m), y, test),
            unique=score(one, y, test),
            validated=score(final, y, test),
            index=final,
            consensus=sum(prediction(m, x) != None for x in test),
        )
    result = dict(seed=seed, domain=d, level=l, initial=ini, biased=len(p), modes=modes)
    if l == 0:
        result["errors"] = threshold(seed, d)
    if l == 6:
        for key, level in [("good", 6), ("bad", 3)]:
            result[key] = transfer(
                seed + 500000, d, order, modes["split"]["index"], level
            )
    if l == 7:
        shuffled = list(y)
        rng(seed, "shuffle").shuffle(shuffled)
        initial = [(x, shuffled[x]) for x, _ in ini]
        m, _ = search(initial, q, shuffled.__getitem__, "split")
        result["noise"] = [m.bit_count(), verified(m, shuffled, val) != None]
    return result


def records(n, run=False):
    if type(n) != int or not 1 <= n <= 99999:
        raise ValueError("number")
    root = BASE / "a43" / str(n)
    key = digest(
        encode(
            signature(
                [
                    "docs/a43-protocol.md",
                    "experiments/a43_learn.py",
                    "experiments/a43_world.py",
                    "experiments/a43_trial.py",
                    "experiments/f12_core.py",
                    "experiments/b31_world.py",
                ]
            )
        )
    )
    rows = []
    with exclusive(root / "lock"):
        grammar()
        for i, d in enumerate(DOMAINS):
            for l in range(8):
                for j in range(16):
                    seed = 3100000 + i * 10000 + l * 100 + j
                    f = root / f"{seed}.bin"
                    tag = key + str(seed)
                    if run and not f.exists():
                        save(f, tag, trial(seed, d, l))
                    row = read(f, tag)
                    assert row["seed"] == seed
                    rows.append(row)
    return key, rows
