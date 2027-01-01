# SPDX-License-Identifier: MPL-2.0
from time import perf_counter_ns as now
from random import Random
import re
import rose_models as legacy
from iris_world import (
    DIMS,
    catalog,
    lessons,
    phrase,
    held,
    worlds,
    oracle,
    solve,
    verify,
    check,
    examination,
    DEV,
    reversal,
)
from iris_ambiguity import cases, trial
from iris_learn import repair


def direct_train(seed):
    rows = []
    for j, (q, g, _) in enumerate(lessons(24)):
        d = worlds("direct/" + str(j))[j % 2]
        rows.append(dict(q=q, doc=d, y=oracle(g, d)[1]))
    return legacy.train(rows, "cross", seed, 4)


def panel(smoke):
    return dict(blind=examination(smoke), ambiguity=list(cases(smoke)))


def audit_panel(p):
    def norm(q):
        return " ".join(re.findall("[a-z]+", q.lower()))

    def grams(q):
        return {q[j : j + 3] for j in range(len(q) - 2)}

    known = {norm(q) for q, _, _ in lessons(384)}
    known.update(norm(reversal(f, g)) for f in DEV for g in catalog(96))
    new = {norm(row["q"]) for row in p["blind"]}
    check(len(new) == len(p["blind"]) and not new & known, "blind duplicates")

    def mask(q):
        return re.sub(
            r"\b(red|blue|cyan|purple|green|yellow|gray|brown|left|right)\b", "_", q
        )

    check(not set(map(mask, known)) & set(map(mask, new)), "template overlap")
    ref = list(map(grams, known))
    near = sum(
        any(len(a & b) >= 0.85 * len(a | b) for b in ref) for a in map(grams, new)
    )
    seen = set()
    for r in p["blind"]:
        docs = worlds(r["key"])
        verify(tuple(r["g"]), docs)
        for d in docs:
            sig = tuple(sorted((o["x"], o["y"]) for o in d["objects"]))
            check(sig not in seen, "duplicate scene")
            seen.add(sig)
    return dict(
        near=near,
        exact=0,
        unique=len(new),
        templates=len(set(map(mask, new))),
        scenes=len(seen),
        shared_intentions=sum(not held(r["g"]) for r in p["blind"]),
    )


def proof(g, docs):
    out = []
    for d in docs:
        actual = solve(g, d)
        check(actual == oracle(g, d), "execution")
        out.append(actual[1])
    return out


def blind_rows(rows, model, aug, robust):
    result = []
    for r in rows:
        docs = worlds(r["key"])
        start = now()
        pred = model.routes(r["q"])
        elapsed = now() - start
        q = r["damaged"]
        bad = model.routes(q)["role"]
        fixed = repair(q) if robust == "repair" else q
        better = (aug if robust == "augment" else model).routes(fixed)["role"]
        forward = model.routes(r["forward"])["role"]
        t = now()
        solution = proof(pred["role"], docs)
        execution = now() - t
        g = tuple(r["g"])
        y = [oracle(g, d)[1] for d in docs]
        result.append(
            dict(
                f=r["f"],
                pred=pred,
                bad=bad,
                better=better,
                proposal=fixed,
                answers=solution,
                ns=[elapsed, execution],
                metrics={
                    **{k: int(v == g) for k, v in pred.items() if k != "reverse"},
                    "reversal": pred["reverse"],
                    "forward": int(forward == g),
                    "answer": int(y == solution),
                    "verified": int(pred["role"] == g and y == solution),
                    "robust": int(better == g) - int(bad == g),
                },
            )
        )
    return result


def combinations(size, model, direct, smoke):
    out = []
    small = set(catalog(24))
    for j, g in enumerate(catalog(size)):
        if not held(g):
            continue
        for f in (3,) if smoke else (2, 3):
            for rev in (False, True):
                q = phrase(g, rev, f)
                docs = worlds(f"composition/{smoke}/{g}/{f}/{rev}")
                pred = model.routes(q)
                answers = proof(pred["slot"], docs)
                verify(g, docs)
                gold = [oracle(g, d)[1] for d in docs]
                familiar = model.slot(phrase(g, rev, 0))
                row = dict(
                    g=g,
                    f=f * 2 + int(rev),
                    slot=pred["slot"],
                    flat=pred["flat"],
                    role=pred["role"],
                    familiar=int(familiar == g),
                    success=int(pred["slot"] == g and answers == gold),
                    answer=int(answers == gold),
                    common=g in small,
                )
                if size == 24:
                    row["direct"] = int(
                        [legacy.predict(direct, q, d, "cross") for d in docs] == gold
                    )
                out.append(row)
    return out


def benchmark(models, smoke):
    queries = [
        (phrase(g, r, f), g)
        for g in catalog(24)
        if held(g)
        for r in (False, True)
        for f in ((3,) if smoke else (2, 3))
    ]
    rng = Random(34)
    for m in models.values():
        m.benchmark(queries[0][0])
    times = {str(k): [] for k in models}
    for _ in range(3 if smoke else 15):
        order = list(models)
        rng.shuffle(order)
        for k in order:
            for q, g in queries:
                idx, t = models[k].benchmark(q)
                times[str(k)].append(t + [int(idx == g)])
    return times


def run(p, models, direct, robust, smoke):
    base = models["384"]
    start = now()
    rows = blind_rows(p["blind"], base, models["aug"], robust)
    combo = {str(n): combinations(n, models[str(n)], direct, smoke) for n in DIMS}
    replies = [trial(base, r) for r in p["ambiguity"]]
    times = benchmark({k: v for k, v in models.items() if k != "aug"}, smoke)
    return dict(
        blind=rows, combo=combo, ambiguity=replies, times=times, elapsed=now() - start
    )


def stable(record):
    return dict(
        blind=[{k: v for k, v in r.items() if k != "ns"} for r in record["blind"]],
        combo=record["combo"],
        ambiguity=[
            {k: v for k, v in r.items() if k != "ns"} for r in record["ambiguity"]
        ],
        correct={k: [v[2] for v in rows] for k, rows in record["times"].items()},
    )
