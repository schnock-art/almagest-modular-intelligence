# SPDX-License-Identifier: MPL-2.0
"""Scorer and block persistence. No reference programs reach interpretation."""

from collections import Counter
import sys
from ling_world import PANELS, cases, scenes, answer, CATALOGUE, ROOTS
from ling_parse import candidates, interpret
from ling_graph import build, compile_goal, execute
from language import parse
from m314_store import BASE, signature, save, read, encode, digest, exclusive
from time import perf_counter_ns as clock


def catalogue():
    result = {}
    for root in ROOTS:
        rows = []
        ids = {}

        def visit(i):
            if i not in ids:
                op, refs = CATALOGUE[i]
                args = [visit(j) for j in refs]
                ids[i] = len(rows)
                rows.append(
                    (
                        op,
                        args,
                        dict(
                            filter_color=["red"],
                            relate=["left"],
                            quantity=[2, "m"],
                            convert=["cm"],
                        ).get(op, []),
                    )
                )
            return ids[i]

        visit(root)
        flags = []
        for old in (True, False):
            try:
                build(rows, old)
                flags.append(True)
            except ValueError:
                flags.append(False)
        result[CATALOGUE[root][0]] = flags
    return result


def same(x, y):
    return type(x) == type(y) and x == y


def score(r, truth, gold, worlds, extra):
    sent = r["decision"] == "answer"
    exact = r["spec"] == gold
    match = sent and same(r["value"], truth[0])
    counter = bool(
        match
        and all(same(execute(r["graph"], s), y) for s, y in zip(worlds[1:], truth[1:]))
    )
    faithful = counter and exact and not extra
    return dict(
        sent=int(sent),
        exact=int(exact),
        match=int(match),
        counter=int(counter),
        faith=int(faithful),
        wrong=int(sent and not faithful),
        partial=int(r["decision"] == "partial"),
        correct_refusal=int(extra and not sent),
        false_refusal=int(not extra and not sent),
    )


def block(panel, i):
    worlds = scenes(PANELS[panel][0] + i)
    items = []
    for family, slot, text, gold in cases(panel, i):
        truth = [answer(gold, s) for s in worlds]
        graph = compile_goal(gold)
        assert all(same(y, execute(graph, s)) for y, s in zip(truth, worlds))
        start = clock()
        parsed = candidates(text)
        elapsed = clock() - start
        extra = slot == "essential"
        preserved = any(
            x["text"].strip() == "and certify its origin"
            and text[slice(*x["span"])] == x["text"]
            for x in parsed["residual"]
        )
        scores = {}
        for mode in ("lexical", "grammar", "raw", "residual", "strict"):
            p = candidates(text, True) if mode == "lexical" else parsed
            r = interpret(
                p,
                worlds[0],
                mode not in ("grammar", "lexical"),
                mode if mode in ("strict", "residual") else "raw",
            )
            scores[mode] = score(r, truth, gold, worlds, extra)
        historical = None
        try:
            historical = parse(text)
        except ValueError:
            pass
        items.append(
            dict(
                family=family,
                slot=slot,
                wording=text,
                goal=gold,
                truth=truth,
                options=parsed["options"],
                residual=parsed["residual"],
                preserved=preserved,
                legacy=historical,
                scores=scores,
                parse_ns=elapsed,
                size=len(encode(graph)),
                nodes=len(graph["nodes"]),
            )
        )
    return dict(
        schema="L4A/1",
        source="procedural",
        author="single research workflow",
        worlds=worlds,
        items=items,
    )


def records(n, panel, run=False):
    if not __debug__ or not n.isdecimal() or not 1 <= int(n) <= 999:
        raise ValueError("run")
    folder = BASE / "ling" / n / panel
    folder.mkdir(exist_ok=True, parents=True)
    key = digest(
        encode(
            [
                sys.version,
                panel,
                signature(
                    [
                        "experiments/" + name + ".py"
                        for name in (
                            "ling_world",
                            "ling_graph",
                            "ling_parse",
                            "ling_trial",
                            "language",
                            "l22_graph",
                        )
                    ]
                ),
            ]
        )
    )
    with exclusive(folder / "lock"):
        for i in range(PANELS[panel][1]):
            path = folder / f"{i}.bin"
            if run and not path.exists():
                save(path, key + str(i), block(panel, i))
            yield read(path, key + str(i))


def select(n, run=False):
    results = {k: Counter() for k in ("lexical", "grammar", "strict", "residual")}
    for row in records(n, "dev", run):
        for v in row["items"]:
            for k in results:
                results[k].update(v["scores"][k])
    return dict(
        unaided=max(("grammar", "lexical"), key=lambda k: results[k]["faith"]),
        gate=max(
            ("strict", "residual"),
            key=lambda k: results[k]["faith"] - 2 * results[k]["wrong"],
        ),
        scores=results,
    )
