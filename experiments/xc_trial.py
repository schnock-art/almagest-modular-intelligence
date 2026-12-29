# SPDX-License-Identifier: MPL-2.0
"""Local provider matrix and physically timed lifetimes."""

import sys
from dataclasses import replace
from time import perf_counter_ns as clock
from sk_class import problem
from sk_trial import flip
from x_world import View, Case
from x_trial import run
from xc_world import rng, evidence, groups, twins
from xc_choice import select, intervene, PROVIDERS, SIMPLE
from a43_cost import Package, measure
from m314_store import BASE, signature, digest, encode, read, save, exclusive


def commission(n, j, garden=False):
    code, ref, _, pool, val, test = problem(
        93000000 + 100 * n + j, ("if", "vote", "gate", "bypass")[j % 4]
    )
    goal = "garden" if garden else "report"
    v = View(
        tuple(test[:8]),
        "bits",
        (1,),
        0,
        goal,
        "draw a garden" if garden else "write a report",
        ("apply", "study", "report", "bloom"),
    )
    return Case(
        v,
        ("study", "apply", "bloom" if garden else "report"),
        tuple(map(ref, v.data)),
        1,
        (flip(code), code),
        ref,
        tuple(pool),
        tuple((x, ref(x)) for x in val),
        "predicates",
    )


def matrix(n, j):
    c = commission(n, j)
    r = rng(n, f"public-{j}")
    hidden = rng(n, f"outcome-{j}")
    budget = r.choice([3, 5, 8, 12])
    horizon = r.choice([1, 2, 8])
    menu = {}
    actual = {}
    for k, prior in zip(PROVIDERS, (0.65, 0.8, 0.99)):
        reliability = r.choice([0.35, 0.7, 0.97]) if k != "school" else 0.99
        m = r.choice([1, 4, 12])
        obs = rng(n, f"experience-{j}-{k}")
        menu[k] = dict(
            estimate=sum(obs.random() < reliability for _ in range(m)) / m,
            support=m,
            history=prior,
            price=r.randrange(1, 5)
            + r.randrange(0, 5) / horizon
            + (3 if k == "school" else 0),
            available=r.random() > 0.15,
        )
        actual[k] = hidden.random() < reliability
    before = clock()
    selection = {
        p: select(menu, budget, p)
        for p in (*PROVIDERS, *SIMPLE, "integrated", "history")
    }
    search_ns = clock() - before
    results = {}
    for k in rng(n, f"sequence-{j}").sample(PROVIDERS, 3):
        if not selection[k]:
            continue
        code = c.lesson[int(actual[k])]
        if k == "school":
            # Classroom access has a finite availability probability.
            log, _ = run(c, "local" if actual[k] else "none")
        elif k == "retained":
            log, _ = run(c, "none", {"code": code})
        else:
            log, _ = run(replace(c, lesson=(code,)), "fixed")
        results[k] = [
            log["success"],
            log["status"],
            log["wall"],
            log["cpu"],
            log["questions"],
        ]
    return dict(
        search_ns=search_ns,
        menu=menu,
        budget=budget,
        horizon=horizon,
        selected=selection,
        results=results,
    )


def workload(n, kind, pack):
    raster = kind == "garden"
    count = 1 if raster else 6
    stable = kind != "changing"
    jobs = [commission(n, 20 + (0 if stable else i), raster) for i in range(count)]

    def life(mode):
        mem = {}
        records = []
        for c in jobs:
            use = intervene(count, stable) if mode == "adaptive" else mode == "retain"
            log, _ = run(c, "local", mem if use else None)
            records.append(
                [
                    log["success"],
                    log["status"],
                    log["wall"],
                    log["stages"],
                    log["questions"],
                    len(log["lessons"]),
                ]
            )
        return records

    out = {}
    for k in rng(n, kind).sample(["adaptive", "fresh", "retain"], 3):
        out[k] = measure(pack, lambda: life(k))
    return out


def build(n, pack):
    a, cost = measure(pack, lambda: evidence(n))
    return dict(
        evidence=a,
        assessment=cost,
        twins=twins(n),
        groups=groups(n),
        matrix=[matrix(n, j) for j in range(8)],
        work={
            k: workload(n, k, pack)
            for k in rng(n, "mix").sample(["repeat", "changing", "garden"], 3)
        },
    )


PANELS = {
    "smoke": (11000, 4),
    "development": (12000, 16),
    "calibration": (13000, 4),
    "stable": (14000, 8),
    "fresh": (15000, 96),
}


def records(number, panel, execute=False):
    if not __debug__ or not number.isdecimal() or not 1 <= int(number) <= 999:
        raise ValueError("run or assertions")
    start, size = PANELS[panel]
    root = BASE / "xc" / number / panel
    root.mkdir(parents=True, exist_ok=True)
    deps = "xc_trial xc_choice xc_evidence xc_world x_plan x_world x_trial sk_port sk_trial sk_class sk_demo a43_learn a43_cost e1_energy m314_store"
    tag = digest(
        encode(
            [sys.version, signature(["experiments/" + d + ".py" for d in deps.split()])]
        )
    )
    rows = []
    with exclusive(root / "lock"):
        pack = None
        if execute:
            try:
                pack = Package()
            except (OSError, AttributeError):
                pass
            run(commission(11000, 0), "local")
        for n in range(start, start + size):
            path = root / f"{n}.bin"
            key = tag + str(n)
            if execute and not path.exists():
                save(path, key, build(n, pack))
            rows.append(read(path, key))
    return rows
