"""Independent finite reference and evaluation ledger checks. No evaluation tuning."""

import sys, random, math, subprocess, statistics, time
from collections import Counter
from a12 import BASE, BENCH, read, key, exchange, program, STAGES, cli


def audit(n, w):
    pin = key()
    all_times = []
    for b in range(24):
        data = read(BASE / "a12" / str(n) / f"{b}.bin", pin + str(b))
        assert data["valid"] == [[True, True]] * 10
        assert (
            data["errors"] == ["incompatible"] * 5
            and data["unsupported"] == "unsupported"
        )
        uses = Counter(op for route in data["use"] for op in set(route))
        assert sorted((op, v) for op, v in uses.items() if v >= 2) == [
            ("eligible", 5),
            ("membership", 3),
        ]
        order = list(STAGES)
        random.Random(940000 + b).shuffle(order)
        assert order == list(data["times"])
        assert all(t[0] > 0 and t[1] > 0 for t in data["times"].values())
        all_times.append(sum(t[1] for t in data["times"].values()))
        r = random.Random(920000 + b)
        x = r.randint(1, 9)
        g = r.random()
        # Independent reconstruction of five requested intermediate and final facts.
        from a12 import cases

        requests = list(cases(random.Random(920000 + b)))
        results = [exchange(w, p)["Ok"] for p, _ in requests]
        for row, want in zip(
            results, [(10 - x) / 10, (20 - x) / 20, x / 10, min(x / 10, g), x * g / 10]
        ):
            assert abs(row[-1]["grade"] - want) < 1e-10
            if len(row) > 2:
                assert row[0] == {"truth": "true"}
        for _ in range(7):
            r.random()
        assert len(data["ranks"]) == 32
        for selected, status in data["ranks"]:
            vals = []
            for _ in range(8):
                a, c, d = r.random(), r.random(), r.random()
                vals.append(
                    [
                        min(d, c, a),
                        math.prod((d, c, a)),
                        max(0.0, math.fsum([a, c, d, -2.0])),
                        math.fsum([a, c, d]),
                        min(d, c, a) >= 0.5,
                    ]
                )
            assert (
                selected == [v.index(max(v)) for v in zip(*vals)]
                and status == "refused"
            )
    print(
        "verified tasks, 768 contest decisions, gates and schedule. Summed ns including warmup/IPC",
        sum(all_times),
    )


def finite(w):
    rng = random.Random(951000)
    for _ in range(100):
        edges = {(rng.randrange(8), rng.randrange(8)) for _ in range(12)}
        reachable = set(edges)
        for _ in range(8):
            reachable |= {(i, j) for i, k in reachable for p, j in edges if k == p}
        got = exchange(
            w, program([dict(relation=[1, 1, sorted(edges)])], ("closure", 0))
        )["Ok"][0]
        assert got["relation"][2] == [list(p) for p in sorted(reachable)]
        pts = [rng.randint(-10, 10) for _ in range(6)]
        q = [rng.randint(-10, 10) for _ in range(6)]
        ref = sum(a * b for a, b in zip(pts, q)) / (math.hypot(*pts) * math.hypot(*q))
        got = exchange(
            w, program([dict(anchors=[1, z]) for z in [pts, q]], ("cosine", 0, 1))
        )["Ok"][0]
        assert abs(got["similarity"] - ref) < 1e-12
    for src, want in [
        (program([dict(grade=0.3)], ("complement", 1)), "incompatible"),
        (program([dict(grade=0.3)], *([("complement", 0)] * 33)), "exhausted"),
        (
            program([dict(anchors=[1, [1]]), dict(anchors=[2, [1]])], ("cosine", 0, 1)),
            "incompatible",
        ),
        (
            program([dict(set=[1, 3]), dict(set=[2, 3])], ("intersection", 0, 1)),
            "incompatible",
        ),
    ]:
        assert exchange(w, src) == {"Err": want}
    print("100 relation and 100 numerical controls, four protected failures")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    with subprocess.Popen([BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as w:
        audit(int(sys.argv[1]), w)
        finite(w)
        w.stdin.close()
        assert w.wait() == 0
    samples = []
    for _ in range(12):
        t = time.perf_counter_ns()
        assert len(cli("math", "list")) == 52
        samples.append(time.perf_counter_ns() - t)
    print("list subprocess including JSON median ns", statistics.median(samples))
