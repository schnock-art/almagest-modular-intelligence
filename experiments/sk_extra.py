"""Separate diagnostics. No deployment from research-only decisions."""

import sys, json
import numpy as np
from sk_class import (
    FAMILIES,
    problem,
    teach,
    execute,
    SPACE,
    grammar,
    learn,
    choose,
    update,
)
from sk_trial import records, flip, reconstruct
from sk_port import offer, Host, factory, local, binding, ORDER
from dataclasses import replace
from m314_store import encode
from d32_trial import Agent, educate, run, trajectory, fit


def environment():
    cal = fit("measure", 7500000)
    out = {}
    for shift in ("stable", "abrupt", "recurring"):
        rows = []
        for i in range(16):
            seed = 7510000 + 100 * i
            tasks = trajectory("measure", shift, seed, 512)
            results = []
            for history, policy in [
                ((1, 40), "adaptive"),
                (educate(3100 + i, "A"), "adaptive"),
                (educate(3100 + i, "W"), "adaptive"),
                (educate(3100 + i, "X"), "adaptive"),
                ((1, 40), "period5"),
                ((1, 40), "period20"),
            ]:
                agent = Agent("measure", policy, 512, seed + 1, history)
                report = run(agent, tasks, cal)[0]["whole"]
                results.append([report["actual"], report["success"], report["brier"]])
            rows.append(results)
        out[shift] = np.mean(rows, axis=0).tolist()
    return out


def portable(code, ref, checks, test):
    # Known basis change, with explicit local translation and new validation.
    local_order = ORDER[::-1]

    def convert(x):
        return int(format(x, "07b")[::-1], 2)

    def check(p, dep="a43.v1", order=ORDER):
        w = factory("local", 9, dep=dep, order=order)
        h = Host()
        swap = order != ORDER
        pairs = tuple((convert(x) if swap else x, y) for x, y in checks)
        if not local(w, h, p, pairs):
            return [0, 0]
        h.grant(w.name, "answer", binding(p), 32)
        return [1, sum(w.use(h, convert(x) if swap else x) == ref(x) for x in test)]

    p = offer(code)
    translated = (code[0], tuple((6 - i, f) for i, f in code[1]))
    return [
        check(p),
        check(p, order=local_order),
        check(
            offer(translated, "student", revision=2, order=local_order),
            order=local_order,
        ),
        check(p, "literal-only"),
        check(p, "none"),
        check(replace(p, convention="reversed")),
        check(replace(p, ports="graph to set")),
    ]


def correct(code, ref, pool, checks, test):
    # Challenge the teacher using an example that distinguishes the inherited rule
    # from the best surviving competitor. No private teacher specification is exposed.
    wrong = flip(code)
    q = list(pool)
    examples = []
    m = learn(())
    for _ in range(16):
        x = choose(m, q, 0, "split")
        q.remove(x)
        y = ref(x)
        m = update(m, x, y)
        examples.append((x, y))
        if m.bit_count() <= 1:
            break
    bad = [x for x, y in examples if execute(wrong, x) != y]
    proposal = reconstruct(examples)
    h = Host()
    w = factory("revision", 11)
    approved = local(
        w,
        h,
        offer(proposal, "student", revision=2, disclosure="share", lineage=("source",)),
        checks,
    )
    if not approved:
        return [0, 0, 0, 0]
    h.grant(w.name, "teach", binding(w.active[0]), 1)
    lesson = w.use(h, op="teach")
    back = factory("source", 77)
    # A distinct disjoint check for the original teacher. No test labels.
    assert len(q) >= 16
    independent = tuple((x, ref(x)) for x in q[:16])
    accepted = local(back, h, lesson, independent)
    return [
        int(bool(bad)),
        sum(execute(wrong, x) == ref(x) for x in test),
        sum(execute(proposal, x) == ref(x) for x in test),
        int(accepted),
    ]


def supplement(n):
    _, rows = records(n)
    portable_rows = []
    repairs = []
    examples = []
    teaching = []
    post = []
    leaks = []
    later = []
    for j, r in enumerate(rows):
        code, ref, _, pool, val, test = problem(r["seed"], FAMILIES[j // 24])
        checks = tuple((x, ref(x)) for x in val)
        portable_rows.append(portable(code, ref, checks, test))
        repairs.append(correct(code, ref, pool, checks, test))
        # Provisional fits and false admissions. Inspect all 128 only offline.
        samples = []
        for name in ("positive", "contrast", "random", "diverse", "student"):
            v = r["school"][name]
            f = reconstruct(v["pairs"])
            samples.append(
                [
                    int(v["admitted"] and any(execute(f, x) != ref(x) for x in SPACE)),
                    int(v["admitted"] and v["operational"] < 32),
                    int(v["admitted"] and all(execute(f, x) == ref(x) for x in pool)),
                ]
            )
        post.append(samples)
        # Deliberately choose a rival that matches a short biased history.
        prior = r["school"]["positive"]["pairs"][:4]
        q = [x for x in pool if x not in dict(prior)]
        vals = []
        for mode in ("adaptive", "correct", "random"):
            for knows in (True, False):
                _, pairs, calls, _ = teach(
                    mode, q, lambda x: execute(code, x), 6, prior if knows else ()
                )
                f = reconstruct(prior + pairs)
                vals.append(
                    [sum(execute(f, x) == ref(x) for x in test), len(pairs), calls]
                )
        teaching.append(vals)
        # Formal support hints specify relationships but omit signs. Distinct from pure examples.
        args = [i for i, _ in code[1]]
        cols = grammar()[0]
        opts = [v for v in cols if sorted(i for i, _ in v[1]) == sorted(args)]
        pairs = r["school"]["random"]["pairs"][:8]
        subset = [v for v in opts if all(execute(v, x) == y for x, y in pairs)]
        f = subset[0]
        examples.append(
            [
                sum(execute(f, x) == ref(x) for x in test),
                len(encode([args, pairs])),
                sum(execute(reconstruct(pairs), x) == ref(x) for x in test),
            ]
        )
        # Challenge actual accepted lessons with extra locally obtained checks.
        rejected = 0
        wrong = 0
        for name in ("positive", "contrast", "random", "diverse"):
            v = r["school"][name]
            f = reconstruct(v["pairs"])
            if not v["admitted"]:
                continue
            unused = [x for x in pool if x not in dict(v["pairs"])]
            m = learn(v["pairs"] + list(checks))
            for _ in range(8):
                if m.bit_count() <= 1:
                    break
                x = choose(m, unused, 0, "challenge")
                unused.remove(x)
                if execute(f, x) != ref(x):
                    rejected += 1
                    break
                m = update(m, x, ref(x))
            else:
                pass
            wrong += int(any(execute(f, x) != ref(x) for x in SPACE))
        leaks.append([wrong, rejected])
        # Student-to-student retransmission under three fresh host decisions.
        lineage = []
        p = offer(code, "source", disclosure="share")
        for k in range(3):
            w = factory(f"local-{k}", k)
            h = Host()
            checks_k = tuple((x, ref(x)) for x in pool[k * 16 : (k + 1) * 16])
            assert local(w, h, p, checks_k) and w.use(h, op="teach") is None
            h.grant(w.name, "teach", binding(p), 1)
            p = w.use(h, op="teach")
            lineage.append(len(p.lineage))
        later.append(lineage)
    return dict(
        ports=np.sum(portable_rows, axis=0).tolist(),
        correction=np.sum(repairs, axis=0).tolist(),
        post=np.sum(post, axis=0).tolist(),
        model=np.sum(teaching, axis=0).tolist(),
        hint=np.sum(examples, axis=0).tolist(),
        challenge=np.sum(leaks, axis=0).tolist(),
        lineage=np.sum(later, axis=0).tolist(),
        environment=environment(),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(supplement(int(sys.argv[1]))))
