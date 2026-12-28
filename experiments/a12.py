"""A1.2 registered controller. Use M4 Python from repository root."""

import sys, random, subprocess, json, time, itertools, math
from collections import Counter
import numpy as np
from m314_store import BASE, ROOT, save, read, digest, encode, signature, exclusive
from e1_energy import Package

BIN = ROOT / "target/release"
AMI = BIN / "ami.exe"
BENCH = BIN / "a12-bench.exe"
ALLOC = BIN / "a12-alloc.exe"
STAGES = "rich98 rich150 thin98 thin150 legacy98 legacy150 plan fresh cached direct scan index property fuzzy plain mean crisp".split()


def program(inputs, *steps):
    return dict(
        schema="ami.math.v1",
        observation="local",
        inputs=inputs,
        steps=[dict(op=s[0], args=s[1:]) for s in steps],
    )


def exchange(w, x):
    w.stdin.write(encode(x) + b"\n")
    w.stdin.flush()
    return json.loads(w.stdout.readline())


def cli(*args):
    return json.loads(subprocess.check_output([AMI, *args]))


def cases(r):
    x = r.randint(1, 9)
    g = r.random()
    s = dict(frame=1, unit="pixel")
    m = dict(frame=2, unit="mm")
    yield (
        program(
            [
                dict(reading=[s, x]),
                dict(curve=[s, dict(triangle=[-10, 0, 10])]),
                dict(truth="true"),
            ],
            ("membership", 0, 1),
            ("eligible", 2, 3),
        ),
        1 - x / 10,
    )
    yield (
        program(
            [dict(reading=[m, y]) for y in [x, 0, 10]]
            + [dict(curve=[m, dict(linear=[[0, 1], [20, 0]])])],
            ("within", 0, 1, 2),
            ("membership", 0, 3),
            ("eligible", 4, 5),
        ),
        1 - x / 20,
    )
    yield (
        program(
            [
                dict(evidence=["true"] * x + ["unknown"] * (10 - x)),
                dict(count=x),
                dict(count=10),
                dict(
                    curve=[dict(frame=0, unit="count"), dict(linear=[[0, 0], [1, 1]])]
                ),
            ],
            ("at_least", 0, 1),
            ("fraction", 1, 2),
            ("membership", 5, 3),
            ("eligible", 4, 6),
        ),
        x / 10,
    )
    yield (
        program(
            [
                dict(relation=[1, 1, [[0, 1]]]),
                dict(relation=[2, 2, [[x, x + 1]]]),
                dict(relation=[1, 2, [[0, x], [1, x + 1]]]),
                dict(grade=g),
                dict(grade=x / 10),
            ],
            ("preserves", 0, 1, 2),
            ("minimum", 3, 4),
            ("eligible", 5, 6),
        ),
        min(g, x / 10),
    )
    yield (
        program(
            [
                dict(costs=[3, [x, 2]]),
                dict(costs=[3, [10, 2]]),
                dict(grade=g),
                dict(grade=x / 10),
            ],
            ("dominates", 0, 1),
            ("product", 2, 3),
            ("eligible", 4, 5),
        ),
        g * x / 10,
    )


def challenges(w, r):
    valid = []
    for name in ["clearance", "anomaly", "constraints", "fit", "risk"]:
        result = cli("a11", "run", f"fixtures/a11/{name}.json")["answer"]
        expected = {
            "fit": {"vector": [dict(frame=0, unit="count"), [2, 3]]},
            "anomaly": {"truth": "unknown"},
        }.get(name, {"truth": "true"})
        valid.append([True, result == expected])
    use = []
    for p, y in cases(r):
        z = exchange(w, p)
        ok = "Ok" in z and abs(z["Ok"][-1]["grade"] - y) <= 1e-10
        valid.append(["Ok" in z, ok])
        use.append(sorted({s["op"] for s in p["steps"]}) if ok else [])
    bad = [
        program([{k: r.random()}, dict(grade=0.5)], ("minimum", 0, 1))
        for k in ("probability", "confidence", "preference", "utility")
    ]
    bad.append(
        program(
            [dict(reading=[dict(frame=i, unit="mm"), r.random()]) for i in [1, 2, 1]],
            ("within", 0, 1, 2),
        )
    )
    errors = [exchange(w, p).get("Err") for p in bad]
    unsupported = exchange(w, program([], ("invent",))).get("Err")
    return dict(valid=valid, use=use, errors=errors, unsupported=unsupported)


def contest(w, r):
    candidates = [[r.random() for _ in range(3)] for _ in range(8)]
    results = {}
    for name, fn in [
        ("minimum", min),
        ("product", math.prod),
        ("luk_and", lambda a: max(0, sum(a) - 2)),
    ]:
        steps = []
        for i in range(8):
            steps.extend([(name, 3 * i, 3 * i + 1), (name, 24 + 2 * i, 3 * i + 2)])
        got = exchange(
            w, program([dict(grade=x) for c in candidates for x in c], *steps)
        )["Ok"]
        values = [v["grade"] for v in got[1::2]]
        assert max(abs(x - fn(c)) for x, c in zip(values, candidates)) <= 1e-10
        results[name] = values
    results["mean"] = [sum(x) / 3 for x in candidates]
    results["crisp"] = [min(x) >= 0.5 for x in candidates]
    veto = exchange(
        w, program([dict(truth="false"), dict(grade=1)], ("eligible", 0, 1))
    )
    return [max(range(8), key=s.__getitem__) for s in results.values()], veto.get("Err")


def block(w, b, meter):
    r = random.Random(920000 + b)
    data = challenges(w, r)
    data["ranks"] = [contest(w, r) for _ in range(32)]
    order = STAGES.copy()
    random.Random(940000 + b).shuffle(order)
    times = {}
    for s in order:
        n = (
            1000000
            if s == "cached"
            else 100000
            if s in ("scan", "property", "plan", "fresh")
            else 400000
        )
        lo = meter.read()
        start = time.perf_counter_ns()
        t, _, rich, thin = exchange(w, [s, n])
        wall = time.perf_counter_ns() - start
        hi = meter.read()
        times[s] = [
            t / n,
            wall,
            (hi - lo) * 3.6e-9 if hi > lo and t >= 50000000 else None,
            rich,
            thin,
        ]
    data["times"] = times
    return data


def key():
    return digest(
        encode(
            [
                signature(["docs/a12-protocol.md", "experiments/a12.py"]),
                *[digest(p.read_bytes()) for p in (AMI, BENCH, ALLOC)],
            ]
        )
    )


def run(n):
    directory = BASE / "a12" / str(n)
    pin = key()
    with exclusive(BASE / "benchmark.lock"):
        meter = Package()
        try:
            with subprocess.Popen(
                [BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE
            ) as w:
                for b in range(24):
                    f = directory / f"{b}.bin"
                    if not f.exists():
                        save(f, pin + str(b), block(w, b, meter))
                    read(f, pin + str(b), verify_only=True)
                w.stdin.close()
                assert w.wait(timeout=10) == 0
        finally:
            meter.close()
    print(pin)


def filtering():
    ports = cli("math", "list")
    assert len(ports) == 52 and len(cli("a11", "list")) == 98
    out = {}
    for op, expected in dict(
        union="union intersection symmetric_difference",
        minimum="minimum maximum product sum_or luk_and luk_or",
        inverse_relation="inverse_relation",
        both="both either resolve xor",
    ).items():
        q = cli("math", "inspect", op)
        typed = [p for p in ports if p["inputs"] == q["entry"]["inputs"]]
        found = [p["id"] for p in q["compatible"]]
        out[op] = [
            len(typed),
            len(found),
            sorted(set(expected.split()) - set(found)),
            sorted(set(found) - set(expected.split())),
        ]
    return out


def review(n):
    pin = key()
    rows = [read(BASE / "a12" / str(n) / f"{b}.bin", pin + str(b)) for b in range(24)]
    a = np.array([v for row in rows for v in row["valid"]])
    delta = [sum(x[1] for x in row["valid"][5:]) / 10 for row in rows]
    timings = {k: np.array([row["times"][k][0] for row in rows]) for k in STAGES}
    idx = np.random.default_rng(930000).integers(24, size=(10000, 24))

    def ci(v, fn):
        return [
            float(fn(v)),
            *np.quantile(fn(np.array(v)[idx], axis=1), [0.0125, 0.9875]),
        ]

    def ratio(x, y):
        return ci(timings[x] / timings[y], np.median)

    ranks = [r[0] for row in rows for r in row["ranks"]]
    names = "minimum product luk_and mean crisp".split()
    shared = Counter(i for cell in rows[0]["use"] for i in cell)
    allocations = subprocess.check_output(
        [ALLOC], input=b"".join(encode([s, 100]) + b"\n" for s in STAGES)
    ).splitlines()
    alloc = {k: json.loads(x)[1:] for k, x in zip(STAGES, allocations, strict=True)}
    energy = [
        row["times"]["cached"][2]
        for row in rows
        if row["times"]["cached"][2] is not None
    ]
    return dict(
        key=pin,
        F01=ci(delta, np.mean),
        F02=a.sum(axis=0).tolist(),
        F03=dict(Counter(v for row in rows for v in row["errors"])),
        unsupported=dict(Counter(row["unsupported"] for row in rows)),
        F04=ratio("rich150", "rich98"),
        thin=ratio("thin150", "thin98"),
        F05=ratio("legacy150", "legacy98"),
        filters=filtering(),
        F08=ratio("fuzzy", "plain"),
        ranking={
            names[i] + "-" + names[j]: sum(x[i] != x[j] for x in ranks)
            for i, j in itertools.combinations(range(5), 2)
        },
        F11=dict(Counter(r[1] for row in rows for r in row["ranks"])),
        F12=shared,
        timing={s: float(np.median(v)) for s, v in timings.items()},
        alloc100=alloc,
        cached_package_J_per_million=energy,
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    action, n = sys.argv[1:]
    assert int(n) > 0
    if action == "run":
        run(int(n))
    elif action == "review":
        print(json.dumps(review(int(n)), indent=2))
    else:
        raise SystemExit("run or review")
