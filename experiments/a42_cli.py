"""Opt-in A4.2 demonstrations and private study controller."""

import json, subprocess, re
from dataclasses import asdict
from time import perf_counter_ns as now
from a42_study import run
from a42_review import review
from analog import retrieve, transfer, execute, acquire, mapping, validate, bind
from analog_world import direct, wake, sensitive
from a12 import BENCH


def demonstration(w):
    bank, t, g, origins = wake(962000, "grove", 0)
    start = now()
    first, records, work = retrieve(bank, t, g)
    matched = now()
    i = first["goal"]
    k = bank[i]
    pairs = records[i]["witness"]
    p = transfer(k, t, g, pairs)
    answer = execute(w, p)
    done = now()
    expected = direct(t, g)
    if answer != expected:
        raise ValueError("verification failed")
    return dict(
        source=asdict(k),
        target=asdict(t),
        goal=g,
        candidates=[asdict(q) for q in bank],
        selection=first,
        diagnostics=records,
        origin_after_selection=origins[i],
        mapping=pairs,
        preserved="root and exact successor incidence including nonedges",
        outside_scope="downstream links, capacities and calibration",
        required="near, compatible code and rooted bijection",
        transferred=p,
        answer=answer,
        alternatives=records[i]["matches"],
        probability=None,
        verification=expected,
        costs=dict(
            search_ns=matched - start, adapt_and_execute_ns=done - matched, work=work
        ),
    )


def counterexample(w):
    s, t = sensitive(966000)
    full = mapping(s, t, "whole")[0][0]
    results = {}
    for g in ["near", "spread"]:
        k = acquire(s, g)
        eligible = (
            validate(k, t, g, full)
            if g == "spread"
            else validate(k, t, g, mapping(s, t, g)[0][0])
        )
        results[g] = dict(
            eligible=eligible,
            unprotected=execute(w, bind(k.code, t, t.root, 1)),
            verified=direct(t, g),
        )
    return dict(
        source=asdict(s),
        target=asdict(t),
        topology=full,
        violation="threshold 2 excludes the second edge for spread",
        results=results,
    )


def crosswake(w):
    # Retrospective selection by panel only. No donor index passed to search.
    result = []
    for seed, mode in [(970706, 1), (970707, 2)]:
        bank, t, g, origins = wake(seed, "pipeline", mode)
        first, records, work = retrieve(bank, t, g)
        out = dict(
            seed=seed,
            goal=g,
            target=asdict(t),
            selection=first,
            work=work,
            donors=len(bank),
            transferred=None,
        )
        if "goal" in first:
            i = first["goal"]
            witness = records[i]["witness"]
            p = transfer(bank[i], t, g, witness)
            out.update(
                origin=origins[i],
                source=asdict(bank[i]),
                mapping=witness,
                program=p,
                transferred=execute(w, p),
            )
        else:
            out["reason"] = (
                "exhausted" if work.get("cuts") else "no eligible rooted correspondence"
            )
        out["independent"] = direct(t, g)
        if out["transferred"] is not None and out["transferred"] != out["independent"]:
            raise ValueError("failed replay")
        result.append(out)
    return result


def main(args):
    if not __debug__:
        raise SystemExit("enable assertions")
    op = args[0] if args else "trace"
    if (
        len(args) > 2
        or len(args) == 2
        and (
            op not in ("review", "run") or not re.fullmatch("[1-9][0-9]{0,4}", args[1])
        )
    ):
        raise SystemExit("analogy COMMAND or analogy run/review N")
    n = int(args[1]) if len(args) > 1 else 1
    if op == "run":
        return run(n)
    if op == "review":
        out = review(n)
    elif op == "gallery":
        from a42_gallery import gallery

        out = gallery()
    else:
        with subprocess.Popen(
            [BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as w:
            if op == "counterexample":
                out = counterexample(w)
            elif op == "crosswake":
                out = crosswake(w)
            else:
                modes = dict(
                    compare="source target goal mapping",
                    discover="selection diagnostics origin_after_selection",
                    explain="preserved required outside_scope mapping alternatives probability",
                    validate="verification answer required",
                    transfer="transferred answer costs",
                    trace="",
                )
                if op not in modes:
                    raise SystemExit("unsupported analogy command")
                data = demonstration(w)
                out = {k: data[k] for k in modes[op].split()} if modes[op] else data
            w.stdin.close()
            if w.wait() != 0:
                raise SystemExit("worker failed")
    print(json.dumps(out, indent=2))
