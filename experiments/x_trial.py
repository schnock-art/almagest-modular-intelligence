# SPDX-License-Identifier: MPL-2.0
"""Role separated acquisition, matched blocks and local checkpoints."""

import json, hashlib, sys, os
from time import perf_counter_ns as clock, process_time_ns as cpu
from dataclasses import replace
from random import Random
from pathlib import Path
from types import SimpleNamespace
from sk_port import binding
from sk_class import teach, execute
from x_world import block, faults, referee, rare
from x_plan import solve, project

ROOT = Path(__file__).resolve().parents[1]


def channel(c, mode):
    v = c.view
    remaining = set(c.pool)
    used = []

    def read():
        assert len(used) < v.probes
        used.append(1)
        return c.gain

    def ask(x):
        assert x in remaining and len(c.pool) - len(remaining) < 16
        remaining.remove(x)
        return c.ref(x)

    def authorise(w, h, p):
        if v.allowed and mode != "withdraw":
            h.grant(w.name, "answer", binding(p), 8)

    def release(dst, cost):
        return (
            v.allowed
            and v.final
            and dst == v.destination == "local"
            and cost <= v.budget
        )

    offers = list(zip(("Iris-draft", "Iris"), c.lesson))
    if mode in ("none", "local") or v.unit != "bits":
        offers = []
    if mode == "random":
        offers = [Random(str(v.data)).choice(offers)]
    if mode == "fixed":
        offers = offers[:1]
    if mode == "other":
        offers = offers[1:]
    return SimpleNamespace(
        read=read,
        ask=ask,
        pool=c.pool,
        offers=offers,
        learn=mode == "local",
        checks=c.checks,
        authorise=authorise,
        release=release,
    )


def run(c, arm="typed", mem=None, styles=(0,)):
    v = c.view
    ch = channel(c, arm)
    if arm == "words":
        v = replace(v, goal="")
    if arm == "subset":
        v = replace(v, ports=tuple(x for x in v.ports if x in c.route))
    route = c.route if arm == "authored" else None
    a, b = clock(), cpu()
    if arm == "direct":
        out = tuple(enumerate(project(v.data, 1, v.limit)))
        log = dict(status="delivered", stages={})
    else:
        out, log = solve(
            v,
            ch,
            route,
            arm if arm in ("all", "agree", "first") else "goal",
            mem,
            styles,
        )
    t = clock()
    log["success"] = referee(c, out)
    log["stages"]["external"] = clock() - t
    log.update(wall=clock() - a, cpu=cpu() - b)
    return log, out


def trial(i, panel):
    a, d, l = block(i, panel)
    r = Random(f"order/{panel}/{i}")
    results = {}
    for c, extra in [
        (a, ["direct"]),
        (d, ["all", "agree", "first"]),
        (l, ["none", "fixed", "other", "withdraw", "random"]),
    ]:
        arms = ["authored", "typed", "words", "subset"] + extra
        r.shuffle(arms)
        results[c.kind] = {k: run(c, k)[0] for k in arms}
    results["faults"] = [(why, run(c)[0]) for why, c in faults(a)]
    results["low"] = run(replace(d, view=replace(d.view, probes=0)))[0]
    for arm in r.sample(["fresh", "retained"], 2):
        mem = {} if arm == "retained" else None
        results[arm] = [run(l, "local", mem)[0] for _ in range(4)]
    if panel == "fresh":
        edge, draws, boundary, candidates = rare(i)
        base = tuple(l.ref(x) for x in range(128))
        truth = tuple(y ^ int(x == edge) for x, y in enumerate(base))
        results["miss"] = [
            int(all(truth[x] == base[x] for x in xs) and truth != base)
            for xs in [
                draws,
                candidates[:8],
                boundary,
                list(dict.fromkeys(boundary[:4] + candidates))[:8],
            ]
        ]
        results["teaching"] = {}
        for mode in ("random", "adaptive", "student", "independent"):
            for wrong in (False, True):
                # A teacher assuming an extra true example came with the student.
                code, pairs, calls, _ = teach(
                    mode,
                    l.pool,
                    l.ref,
                    prior=l.checks[:1] if wrong and mode == "adaptive" else (),
                )
                from sk_trial import reconstruct

                learned = reconstruct(pairs)
                results["teaching"][mode + str(wrong)] = [
                    calls,
                    len(pairs),
                    sum(execute(learned, x) == y for x, y in zip(l.view.data, l.truth)),
                ]
        results["ports"] = []
        for convert in (lambda x: x ^ 127, lambda x: x & ~(1 << l.lesson[1][1][0][0])):
            pred = lambda x: l.ref(convert(x))
            results["ports"].append(
                [
                    all(pred(x) == y for x, y in l.checks),
                    sum(pred(x) != y for x, y in zip(l.view.data, l.truth)),
                ]
            )
    return results


def key():
    files = sorted((ROOT / "experiments").glob("*.py"))
    return hashlib.sha256(
        sys.version.encode()
        + b"".join(
            p.name.encode() + p.read_bytes()
            for p in files
            if p.name.startswith(
                ("x_plan", "x_trial", "x_world", "sk_", "a43_", "f12_", "o1_")
            )
        )
    ).hexdigest()


def records(n, panel, execute_run=False):
    from m314_store import exclusive

    parent = ROOT / "target/experiments/x1"
    parent.mkdir(exist_ok=True)
    with exclusive(parent / "lock"):
        return load_blocks(n, panel, execute_run)


def load_blocks(n, panel, execute_run):
    assert panel in ("stable", "fresh") and n.isdecimal() and 1 <= int(n) <= 999
    base = ROOT / "target/experiments/x1" / n / panel
    fingerprint = key()
    rows = []
    if execute_run:
        base.mkdir(parents=True, exist_ok=True)
    for i in range(8 if panel == "stable" else 64):
        path = base / f"{i}.json"
        if execute_run and not path.exists():
            raw = json.dumps([fingerprint, panel, i, trial(i, panel)], sort_keys=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps([hashlib.sha256(raw.encode()).hexdigest(), raw]))
            os.replace(tmp, path)
        digest, raw = json.loads(path.read_text())
        assert hashlib.sha256(raw.encode()).hexdigest() == digest
        k, p, j, row = json.loads(raw)
        assert (k, p, j) == (fingerprint, panel, i)
        rows.append(row)
    return rows
