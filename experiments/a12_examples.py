"""Executable examples for every companion ID and a bounded type-only search."""

import json, sys, subprocess
from a12 import program, cli, BENCH, exchange


def examples():
    a, b = [dict(set=[1, i]) for i in (3, 6)]
    yes, no, maybe = [dict(truth=v) for v in ("true", "false", "unknown")]
    for name, m in zip(
        ("union", "intersection", "difference", "symmetric_difference"), (7, 2, 1, 5)
    ):
        yield name, [a, b], dict(set=[1, m])
    yield "member", [dict(atom=[1, 0]), a], yes
    yield "subset", [a, b], no
    yield "cardinality", [b], dict(count=2)

    def rel(*pairs):
        return dict(relation=[1, 1, list(pairs)])

    r = rel([0, 1], [1, 2])
    ident = rel([0, 0], [1, 1], [2, 2])
    yield "cartesian", [a, b], rel([0, 1], [0, 2], [1, 1], [1, 2])
    yield "inverse_relation", [r], rel([1, 0], [2, 1])
    yield "compose_relation", [r, r], rel([0, 2])
    yield "closure", [r], rel([0, 1], [0, 2], [1, 2])
    yield "domain", [r], a
    yield "image", [a, r], b
    yield "equivalence", [ident], yes
    yield "partial_order", [ident], yes
    yield "total_order", [ident], no
    yield "preserves", [r, ident, ident], no
    yield "subrelation", [r, ident], no
    e = dict(evidence=["true", "unknown"])
    yield "pair", [yes, maybe], e
    yield "append", [e, no], dict(evidence=["true", "unknown", "false"])
    for op, x in (("any", yes), ("all", maybe)):
        yield op, [e], x
    for op, x in (("at_least", yes), ("exactly", maybe)):
        yield op, [e, dict(count=1)], x
    for op, x in dict(
        xor=maybe, both=maybe, either=yes, entails=maybe, resolve=yes
    ).items():
        yield op, [yes, maybe], x
    yield "negate", [no], yes
    s = dict(frame=2, unit="mm")
    read = lambda x: dict(reading=[s, x])
    grade = lambda x: dict(grade=x)
    yield "membership", [read(1), dict(curve=[s, dict(triangle=[0, 2, 4])])], grade(0.5)
    for name, x in dict(
        minimum=0.25,
        maximum=0.75,
        product=0.1875,
        sum_or=0.8125,
        luk_and=0,
        luk_or=1,
        residuum=0.5,
    ).items():
        yield name, [grade(0.75), grade(0.25)], grade(x)
    yield "cut", [grade(0.8), grade(0.81)], no
    yield "complement", [grade(0.25)], grade(0.75)
    yield "hedge", [grade(0.5), dict(exponent=3)], grade(0.125)
    yield "eligible", [yes, grade(None)], grade(None)
    yield "max_min", [dict(grades=[0.7, 0.4]), dict(grades=[0.6, 0.8])], grade(0.6)
    yield "grade_at", [dict(grades=[0.1, None]), dict(count=1)], grade(None)
    yield (
        "cosine",
        [dict(anchors=[2, [1, 0]]), dict(anchors=[2, [0, 2]])],
        dict(similarity=0),
    )
    yield "entropy", [dict(distribution=[0.25] * 4)], dict(bits=2)
    yield "dominates", [dict(costs=[1, [2, 4]]), dict(costs=[1, [2, 5]])], yes
    yield "within", [read(1), read(2), read(1)], yes
    p = dict(polygon=[s, [[0, 0], [4, 0], [4, 3], [0, 3]]])
    yield "area", [p], dict(area=[s, 12])
    yield "perimeter", [p], read(14)
    yield "weighted", [dict(samples=[s, [[1, 1], [4, 2]]])], read(3)
    yield (
        "fraction",
        [dict(count=1), dict(count=2)],
        dict(reading=[dict(frame=0, unit="count"), 0.5]),
    )


def search(ports):
    # All unary chains of at most three steps, zero knowledge of desired semantics.
    frontier = [("Relation", [])]
    for _ in range(3):
        pending = []
        for kind, path in frontier:
            for e in ports:
                if e["inputs"] != [kind]:
                    continue
                route = path + [e["id"]]
                if e["output"] == "Count":
                    yield route
                else:
                    pending.append((e["output"], route))
        frontier = pending


def main():
    ports = cli("math", "list")
    checked = set()
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        for name, args, answer in examples():
            p = program(args, (name, *range(len(args))))
            assert exchange(w, p) == {"Ok": [answer]}, name
            checked.add(name)
            if name in sys.argv[1:]:
                print(json.dumps(p))
        assert checked == {e["id"] for e in ports}
        print(len(checked), "contracts verified")
        for route in search(ports):
            p = program(
                [dict(relation=[1, 1, [[0, 1], [0, 2]]])],
                *((op, i) for i, op in enumerate(route)),
            )
            print(route, exchange(w, p)["Ok"][-1])
        w.stdin.close()
        assert w.wait() == 0


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    main()
