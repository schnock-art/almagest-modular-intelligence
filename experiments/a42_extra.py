"""Separate diagnostics frozen after the primary panel. No promotion."""

import subprocess, json
from dataclasses import replace
from collections import Counter
from a12 import BENCH, exchange, program
from analog import Scene, acquire, bind, execute, mapping, recipe, investigate
from analog_world import paired, direct, reference, wake, show, stream
from a42_study import ledger, mapping_ranks


def relay(w, seed, symmetric):
    edges = [(0, 1, 3), (0, 2, 3), (1, 3, 3), (2, 4, 1 if seed % 2 else 3)]
    if not symmetric:
        edges[-1] = (1, 4, 2)

    def present(name):
        rng = stream(seed, name)
        hidden = stream(seed, name).sample(range(5), 5)[1]
        return show(edges, 5, rng, limit=2), hidden

    s, role = present("designated")
    t, hidden = present("unmarked")
    result = resolve(w, s, role, t)
    truth = direct(replace(t, root=hidden), "spread")
    result["observed"] = (
        result["decision"]
        if result["decision"] is not None
        else result["alternatives"][hidden]
    )
    result["truth"] = truth
    assert result["observed"] == truth
    return result


def resolve(w, s, role, t):
    # Match the blueprint. Apply local operating limits only after binding.
    if s.limit != t.limit:
        raise ValueError("limit")
    choices, _, cut = mapping(s, t, "whole")
    if cut or not choices:
        raise ValueError("incomplete")
    code = acquire(s, "spread").code
    answers = {}
    for choice in choices:
        node = dict(choice)[role]
        answers[node] = execute(w, bind(code, t, node, s.limit))
    distinct = set(answers.values())
    return dict(
        alternatives=answers,
        first=next(iter(answers.values())),
        decision=next(iter(distinct)) if len(distinct) == 1 else None,
    )


def counts(w):
    # All loop-free 3-node binary relations, including the empty carrier projection.
    pairs = [(i, j) for i in range(3) for j in range(3) if i != j]
    records = []
    for mask in range(64):
        r = [p for i, p in enumerate(pairs) if mask & (1 << i)]
        parts = []
        for head in [(), ("closure",), ("inverse_relation",)]:
            steps = [(op, 0) for op in head] + [
                ("domain", len(head)),
                ("cardinality", len(head) + 1),
            ]
            parts.append(program([dict(relation=[1, 1, r])], *steps))
        answers = [execute(w, p) for p in parts]
        assert answers == [len({i for i, j in r})] * 2 + [len({j for i, j in r})]
        records.append(answers)
    return dict(
        total=len(records),
        inverse_disagrees=sum(a != c for a, b, c in records),
        closure_disagrees=sum(a != b for a, b, c in records),
    )


def a3_probe():
    from a3_tasks import clause
    from a3 import rpc, BIN

    with subprocess.Popen([BIN], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        send = rpc(w)
        s = clause("route", [0, 2, 3], "node", [[0, 1], [1, 2]], "source", "a", "one")
        send("source", [dict(id="known", recipe="path", example=s)])
        tests = [
            dict(
                observation="query",
                budget=32,
                clauses=[clause("route", [2, 0, 3], "node", links, "new", "b", "two")],
            )
            for links in ([[2, 1], [1, 0]], [[2, 1], [2, 0]])
        ]
        out = send("evaluate", ["structural", tests])[1]
        w.stdin.close()
        assert w.wait() == 0
        return out


def ambiguity(w):
    base = Scene(0, (1, 2, 3), ((0, 1, 3),))
    out = {}
    for label, edge in [("irrelevant", (2, 1, 2)), ("decisive", (1, 2, 2))]:
        worlds = [base, replace(base, arcs=base.arcs + (edge,))]
        ans = investigate(worlds, "spread")
        out[label] = [ans, [direct(z, "spread") for z in worlds]]
    # Functional agreement despite an extra shortcut, and different direct counts.
    chain = replace(base, arcs=base.arcs + ((1, 2, 3),))
    shortcut = replace(chain, arcs=chain.arcs + ((0, 2, 3),))
    out["shortcut"] = {
        g: [execute(w, bind(recipe(g), z, z.root, 1)) for z in (chain, shortcut)]
        for g in ("near", "spread")
    }
    out["anchors"] = []
    for a in [[1, 2, 3], [3, 2, 1], [2, 4, 6]]:
        out["anchors"].append(
            exchange(
                w,
                program(
                    [dict(anchors=[1, i]) for i in ([1, 2, 3], a)], ("cosine", 0, 1)
                ),
            )["Ok"][0]["similarity"]
        )
    return out


def follow(w):
    out = {}
    for sym in (True, False):
        rows = [relay(w, (993000 if sym else 994000) + i, sym) for i in range(48)]
        out["symmetric" if sym else "asymmetric"] = dict(
            n=len(rows),
            requests=sum(x["decision"] is None for x in rows),
            wrong_first=sum(x["first"] != x["truth"] for x in rows),
            wrong_final=sum(x["observed"] != x["truth"] for x in rows),
        )
    sources = Counter()
    for i in range(96):
        x = ledger(w, *wake(991000 + i, "pipeline", 1))
        if x["valid"]:
            assert x["outcomes"]["goal"] == x["truth"]
            sources[x["origins"][x["first"]["goal"]]] += 1
    out["fresh_spread"] = sources
    rates = Counter()
    for i in range(48):
        s, t, u = paired(992000 + i, "grove")
        rank = mapping_ranks(w, s, u)
        ref = reference(s, u, "spread")
        for k, m in rank.items():
            rates[k] += int(m in ref)
        rates["differ"] += int(rank["minimum"] != rank["product"])
    out["fresh_grove"] = rates
    return out


def orientation(w):
    counts = Counter()
    for i in range(48):
        s, t, u = paired(995000 + i, "pipeline")
        possibles = [
            p for p in (False, True) if mapping(s, replace(t, reverse=p), "whole")[0]
        ]
        assert t.reverse in possibles
        counts[len(possibles)] += 1
    return counts


def main():
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        result = dict(
            replication=follow(w),
            equivalence=counts(w),
            ambiguity=ambiguity(w),
            orientations=orientation(w),
            a3=a3_probe(),
        )
        w.stdin.close()
        assert w.wait() == 0
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    main()
