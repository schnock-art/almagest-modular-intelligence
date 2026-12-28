"""Registered block runner. All shadow choices frozen before scoring."""

import random, tracemalloc
from m314_store import read, save, signature, exclusive, digest, encode
from o1_ports import HOME, guard
from i_study import send, key as old_key
from j_garden import goal, proposals, scene, svg, preview, margin, frozen
from j_policy import train, prob, scores, allocate
from j_observer import observe


def key():
    return digest(
        encode(
            [
                old_key(),
                signature(
                    [
                        "experiments/" + p + ".py"
                        for p in (
                            "j_trial",
                            "j_garden",
                            "j_policy",
                            "j_observer",
                            "i_probe",
                        )
                    ]
                ),
            ]
        )
    )


def panel(stage, j):
    designs = (
        ["plain", "wave"] if stage != "test" else ["plain", "wave", "vine", "knot"]
    )
    modes = ["native", "small"] if stage != "test" else ["native", "small", "shift"]
    start = {"dev": 120000, "cal": 140000, "test": 160000}[stage]
    return [
        goal(start + 100 * j + 10 * i + k + 3 * (j % 3), d, m)
        for i, d in enumerate(designs)
        for k, m in enumerate(modes)
    ]


def deliver(g, c):
    b = svg(scene(g, c))
    file, b = send(g, b)
    return dict(file=file, sha=digest(b), observation=observe(g, b))


def acquire(gs):
    data = []
    for g in gs:
        c = next(proposals(g))
        p = preview(g, c)
        r = deliver(g, c)
        data.append(dict(goal=g, prediction=p, result=r))
    return data


def calibrate(rows):
    return train(
        [
            (r["goal"], r["prediction"], r["result"]["observation"]["valid"])
            for r in rows
        ]
    )


def shadow(g, models):
    cs = list(proposals(g))
    ps = [preview(g, c) for c in cs]
    ix = range(8)

    def best(k, attr="valid"):
        return max(range(k), key=lambda i: (ps[i][attr], ps[i]["observables"]["area"]))

    choices = dict(
        first=0,
        random=random.Random(g["seed"] + 91).randrange(8),
        geometry=max(
            ix, key=lambda i: (cs[i]["radius"] >= g["min_radius"], cs[i]["radius"])
        ),
        frozen=frozen(g, cs[:8]),
        margin=max(ix, key=lambda i: margin(g, cs[i])),
        pixels=best(8, "pixels"),
        combined=best(8),
    )
    for k in (1, 2, 4, 8, 16):
        choices[str(k)] = best(k)
    history = {}
    for h, model in models.items():
        qs = [prob(model, p) for p in ps[:8]]
        n = next((j + 1 for j, v in enumerate(qs) if v >= 0.8), 8)
        history[h] = [
            n,
            max(range(n), key=lambda i: (qs[i], ps[i]["observables"]["area"])),
        ]
    choices["adaptive"] = history["broad"][1]
    choices["early"] = next((i for i in ix if ps[i]["valid"]), best(8))
    frozen_record = dict(
        predictions=ps, choices=choices, history=history, scores=scores(models, ps[0])
    )
    stamp = digest(encode(frozen_record))
    outcomes = [observe(g, svg(scene(g, c))) for c in cs]
    return dict(goal=g, forecast=frozen_record, stamp=stamp, outcomes=outcomes)


def operate(gs, model, method):
    out = []
    for g in gs:
        decision, c = allocate(g, model, method)
        out.append(dict(decision=decision, result=deliver(g, c)))
    return out


def measure(m, fn, *args):
    meta, x = m.observe(None, lambda: fn(*args))
    if isinstance(x, dict) and "error" in x:
        raise ValueError(x)
    meta.pop("samples")
    return dict(meter=meta, data=x)


def path(n, label):
    return HOME / f"j-{n}-{label}.bin"


def run(n, dev=False):
    from e42_local import Meter

    guard()
    token = key()
    m = Meter()
    try:
        warm = panel("dev", 9)[0]
        tracemalloc.start()
        allocate(warm, {}, "combined")
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        with exclusive(path(n, "lock")):
            cp = path(n, "cal")
            if not cp.exists():
                cal = measure(
                    m,
                    acquire,
                    [
                        g
                        for j in range(2 if dev else 40)
                        for g in panel("dev" if dev else "cal", j)
                    ],
                )
                fit = measure(m, calibrate, cal["data"])
                save(cp, token, dict(cal=cal, fit=fit, peak=peak))
            bundle = read(cp, token)
            models = bundle["fit"]["data"]
            for j in range(1 if dev else 32):
                p = path(n, j)
                if p.exists():
                    read(p, token)
                    continue
                gs = panel("dev", 7) if dev else panel("test", j)
                rows = measure(m, lambda: [shadow(g, models) for g in gs])
                ops = {}
                for label, subset in [
                    ("familiar", [g for g in gs if g["design"] == "plain"]),
                    ("rich", [g for g in gs if g["design"] != "plain"]),
                ]:
                    ops[label] = {
                        method: measure(m, operate, subset, models["broad"], method)
                        for method in random.Random(109 + j).sample(
                            ["frozen", "combined", "adaptive"], 3
                        )
                    }
                save(p, token, dict(rows=rows, ops=ops, model=digest(encode(models))))
    finally:
        m.close()
    print("completed", n, token)
