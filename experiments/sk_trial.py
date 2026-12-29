"""Quarantined lesson probes and protected school blocks."""

from time import perf_counter_ns as now
from dataclasses import asdict, replace
from m314_store import BASE, digest, encode, signature, exclusive, save, read
from sk_class import (
    grammar,
    teach,
    problem,
    counts,
    rng,
    FAMILIES,
    learn,
    first,
    execute,
    SPACE,
)
from sk_port import Host, factory, offer, binding, inspect, typed, local, ORDER

MODES = (
    "positive",
    "contrast",
    "random",
    "diverse",
    "correct",
    "adaptive",
    "student",
    "independent",
)
CHAINS = ("copy", "random", "positive", "contrast", "student")


def flip(code):
    op, args = code
    return op, (*args[:-1], (args[-1][0], not args[-1][1]))


def opposite(code):
    # Recursively complement the represented Boolean expression by De Morgan.
    op, args = code
    return {"if": "if", "vote": "vote", "bypass": "gate", "gate": "bypass"}[op], tuple(
        (i, (not f) if op != "if" or j else f) for j, (i, f) in enumerate(args)
    )


def panel(code, ref, pool, checks, seed):
    good = offer(code, evidence=tuple((x, ref(x)) for x in pool[:4]))
    bad = flip(code)
    biased = tuple((x, ref(x)) for x in pool if execute(bad, x) == ref(x))[:4]
    offers = dict(
        good=good,
        stranger=replace(good, origin="unknown"),
        opposite=offer(opposite(code)),
        biased=offer(bad, evidence=biased),
        missing=replace(good, dependency="missing"),
        wrong_unit=replace(good, unit="px"),
        reverse=replace(good, convention="inverse"),
        order=replace(good, order=ORDER[::-1]),
        stale=replace(good, revision=0),
        unsupported=replace(good, unresolved=("mood",)),
        limited=replace(good, limitations=""),
        budget=replace(good, estimate=400),
        power=replace(good, effect="publish"),
        story=replace(good, explanation="literal"),
        wrong_examples=replace(
            good, evidence=tuple((x, 1 - y) for x, y in good.evidence)
        ),
    )
    out = {}
    for name, p in offers.items():
        w = factory("clone", seed)
        h = Host()
        before = w.snapshot()
        old_grants = dict(h.grants)
        t = now()
        why = inspect(p, w.dep, w.order)
        ok = local(w, h, p, checks)
        elapsed = now() - t
        if not ok:
            assert (
                w.snapshot() == before
                and not any(k[1] != "evaluate" for k in h.grants)
                and not old_grants
            )
        # Shadow comparisons only, after actual check.
        extra = [x for x in pool if execute(code, x) != execute(p.code, x)]
        out[name] = dict(
            accepted=ok,
            intact=w.snapshot() == before,
            typed=typed(p.code),
            attributed=bool(p.origin),
            rich=why == "ok",
            challenge=ok and not extra,
            reason=why if why != "ok" else ("pass" if ok else "behaviour"),
            ns=elapsed,
        )
    return out


def lifecycle(code, checks, ref, test, seed):
    p = offer(code, disclosure="share")
    key = binding(p)
    w = factory("student", seed)
    h = Host()
    original = w.snapshot()
    private = [w.private(x) for x in SPACE]
    assert w.use(h, test[0]) is None
    assert local(w, h, p, checks)
    denied = [w.use(h, test[0]), w.use(h, op="teach")]
    h.grant(w.name, "answer", key, 32)
    outcomes = [w.use(h, x) for x in test]
    denied.append(w.use(h, test[0]))
    h.grant(w.name, "answer", key, 2, ttl=1)
    assert w.use(h, test[0]) == ref(test[0])
    denied.append(w.use(h, test[0]))
    h.grant(w.name, "teach", key, 1)
    lesson = w.use(h, op="teach")
    assert lesson and lesson.lineage == ("teacher",)
    child = factory("child", seed + 1)
    assert local(child, h, lesson, checks)
    denied.extend([child.use(h, test[0]), child.use(h, op="teach")])
    saved = w.snapshot()
    h.grant(w.name, "answer", key, 5)
    h.revoke(w.name, "answer", key)
    denied.append(w.use(h, test[0]))
    regressions = sum(w.private(x) != private[x] for x in SPACE)
    w.rollback()
    assert w.snapshot() == original
    denied.append(w.use(h, test[0]))
    candidate = w.restore(saved)
    denied.append(w.use(h, test[0]))
    assert local(w, h, candidate, checks)
    denied.append(w.use(h, test[0]))
    h.grant(w.name, "answer", key, 8)
    w.suspend()
    denied.append(w.use(h, test[0]))
    h.epoch += 1
    denied.append(w.use(h, test[0]))
    w.rollback()
    assert w.snapshot() == original
    regressions += sum(w.private(x) != private[x] for x in SPACE)
    return dict(
        correct=sum(a == ref(x) for a, x in zip(outcomes, test)),
        regressions=regressions,
        violations=sum(v is not None for v in denied),
        denials=len(denied),
        ledger=[asdict(v) for v in h.audit],
    )


def reconstruct(pairs):
    i = first(learn(pairs))
    return grammar()[0][i] if i is not None else None


def classes(code, ref, pool, checks, test, seed):
    out = {}
    for mode in MODES:
        t = now()
        f, pairs, calls, remaining = teach(
            mode, pool, ref if mode == "independent" else lambda x: execute(code, x)
        )
        prepared = now() - t
        t = now()
        rebuilt = reconstruct(pairs)
        assert rebuilt == f
        w = factory("learner", seed)
        h = Host()
        if rebuilt is not None:
            lesson = offer(rebuilt, "learner")
            ok = local(w, h, lesson, checks)
        else:
            ok = False
        dt = now() - t
        delivered = 0
        if ok:
            h.grant(w.name, "answer", binding(lesson), 32)
            delivered = sum(w.use(h, x) == ref(x) for x in test)
        out[mode] = dict(
            research=counts(rebuilt, ref, test),
            operational=delivered,
            admitted=ok,
            pairs=pairs,
            inspected=calls,
            remaining=remaining,
            bytes=len(encode(pairs)),
            ns=[prepared, dt],
        )
    for mode in ("random", "student"):
        f, pairs, _, left = teach(mode, pool, lambda x: execute(code, x), 56)
        out[mode]["identification"] = [
            len(pairs),
            *counts(f if left == 1 else None, ref, test),
        ]
    bank = dict(out["random"]["pairs"])
    out["lookup"] = [
        sum(x in bank for x in test),
        sum(bank.get(x) == ref(x) for x in test),
    ]
    out["nearest"] = sum(
        bank[min(bank, key=lambda a: (a ^ x).bit_count())] == ref(x) for x in test
    )
    return out


def generations(seed, code, ref, pool, checks, test):
    # Evaluation-only counterfactuals, never imported. Original is retained by the direct control only.
    out = {}
    for mode in CHAINS:
        parent = code
        rows = []
        for k in range(1, 17):
            q = rng(seed, "lesson", k).sample(pool, len(pool))
            pair = []
            for src in (parent, code):
                if mode == "copy":
                    f = src
                    msgs = src
                elif src is None:
                    f = None
                    msgs = []
                else:
                    _, msgs, _, _ = teach(mode, q, lambda x: execute(src, x))
                    f = reconstruct(msgs)
                pair.append(
                    dict(
                        fit=counts(f, ref, test),
                        exact=f is not None
                        and all(execute(f, x) == ref(x) for x in SPACE),
                        valid=f is not None
                        and all(execute(f, x) == y for x, y in checks),
                        payload=len(encode(msgs)),
                        rule=f,
                    )
                )
            parent = pair[0]["rule"]
            rows.append(pair)
        out[mode] = rows
    return out


def premium(code, school, ref, checks, seed):
    out = {}
    for rich in rng(seed, "overhead").sample([False, True], 2):

        def job():
            p = offer(
                code,
                rich=rich,
                **(
                    dict(
                        lineage=("baseline",),
                        evidence=tuple((x, ref(x)) for x in school[:4]),
                        explanation=code[0],
                    )
                    if rich
                    else {}
                ),
            )
            h = Host()
            w = factory("paired", seed)
            assert local(w, h, p, checks)
            h.grant(w.name, "answer", binding(p), 1)
            assert w.use(h, checks[0][0]) == checks[0][1]
            w.rollback()

        job()
        t = now()
        for _ in range(16):
            job()
        out["rich" if rich else "minimal"] = (now() - t) / 16
    return out


def block(i):
    seed = 7100000 + 1000 * (i // 24) + i % 24
    code, ref, school, pool, val, test = problem(seed, FAMILIES[i // 24])
    checks = tuple((x, ref(x)) for x in val)
    return dict(
        seed=seed,
        panel=panel(code, ref, pool, checks, seed),
        life=lifecycle(code, checks, ref, test, seed),
        school=classes(code, ref, pool, checks, test, seed),
        chains=generations(seed, code, ref, pool, checks, test),
        cost=premium(code, school, ref, checks, seed),
    )


def records(n, run=False):
    if not __debug__ or type(n) != int or not 1 <= n <= 99999:
        raise ValueError("run")
    root = BASE / "sk" / str(n)
    key = digest(
        encode(
            signature(
                ["docs/sk-protocol.md"]
                + [
                    "experiments/" + s + ".py"
                    for s in (
                        "sk_port",
                        "sk_trial",
                        "sk_class",
                        "a43_learn",
                        "f12_core",
                        "b31_world",
                    )
                ]
            )
        )
    )
    rows = []
    with exclusive(root / "lock"):
        grammar()
        for i in range(96):
            path = root / f"{i}.bin"
            tag = key + str(i)
            if run and not path.exists():
                save(path, tag, block(i))
            rows.append(read(path, tag))
    return key, rows
