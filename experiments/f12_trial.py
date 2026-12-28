"""Registered blocks and paired review."""

from time import perf_counter_ns as clock
from statistics import median, mean
from m314_store import BASE, exclusive, encode, digest, signature, save, read
from f12_core import (
    rng,
    Concept,
    Reading,
    hypot,
    allow,
    Grade,
    aggregate,
    pool,
    OPS,
    METHODS,
    edit,
    ART,
    grades,
    valid,
    structure,
    draw,
    raster,
    inspect,
    choose,
    np,
    cv,
)

B = (1, 2, 4, 8, 16, 32, 64)


def context(seed):
    s = rng(seed, "context")
    out = []
    for _ in range(32):
        r = s.choice([4, 8, 24, 48])
        x, y = [s.uniform(-2 * r, 2 * r) for _ in range(2)]

        def hit(d, scale, curve="linear"):
            return (
                Concept("near", "distance", "px", "local", scale, curve)
                .evaluate(Reading(d, 0, "px", "local", "observed"))[0]
                .value
                >= 0.5
            )

        d = hypot(x, y)
        t = hypot((7 - 3 * y) - 7, (8 + 3 * x) - 8)
        out.append(
            [
                x * x + y * y <= r * r,
                hit(d, 2 * r),
                hit(d, 20),
                hit(t, 6 * r),
                d <= r,
                hit(d, 2 * r, "gaussian"),
            ]
        )
    return out


def demand(seed):
    def norm(a):
        return [x / sum(a) for x in a]

    s = rng(seed, "demand")
    t = norm([s.uniform(0.1, 0.4) for _ in range(4)])
    ps = [[x / 2 for x in p] for p in pool(seed + 5000, "random")]
    g = {i: grades(p, t) for i, p in enumerate(ps) if sum(p) <= 1}

    def service(i, d):
        return sum(map(min, ps[i], d)) if i is not None else 0

    winners = {op: choose(g, op) for op in OPS}
    winners["direct"] = max(g, key=lambda i: service(i, t), default=None)
    s = rng(seed, "actual")
    actual = norm([v * s.uniform(0.8, 1.2) for v in t])
    return dict(
        target=t,
        actual=actual,
        winners=winners,
        utility={k: service(i, actual) for k, i in winners.items()},
    )


def retention(seed, mode):
    a, b = [edit(seed, mode, x) for x in (False, True)]
    return sum(a[k] == b[k] for k in a if not k.startswith("0."))


def trial(seed):
    n = 5 + (seed - 2100000) % 3
    methods = METHODS.copy()
    rng(seed, "order").shuffle(methods)
    gen = {}
    ns = {}
    pixels = {}
    times = []
    scores = {}
    for method in methods:
        start = clock()
        ps = list(pool(seed, method))
        ok = [valid(n, p) for p in ps]
        ns[method] = clock() - start
        gen[method] = []
        for k in B:
            good = [p for i, p in enumerate(ps[:k]) if ok[i]]
            gen[method].append(
                [
                    len(good),
                    len({structure(n, p) for p in good}),
                    len({tuple(int(v * 4) for v in p[:3]) for p in good}),
                    next((i + 1 for i in range(k) if ok[i]), None),
                ]
            )
        if method != "random":
            continue
        again = list(pool(seed, method))
        replay = ps == again and draw(n, ps[0]) == draw(n, again[0])
        inspect(raster(draw(n, ART)), n)
        aggregate(grades(ART, ART), "product")
        for i, p in enumerate(ps):
            if not ok[i]:
                continue
            t = clock()
            g = grades(p, ART)
            aggregate(g, "product")
            a = clock()
            rgb = raster(draw(n, p))
            passed, obs = inspect(rgb, n)
            b = clock()
            times.append([a - t, b - a])
            scores[i] = g
            pixels[i] = [
                passed,
                obs,
                cv.resize(rgb, (8, 8), interpolation=cv.INTER_AREA)[:, :, 0].tolist(),
            ]
    winners = {
        op: [choose({i: v for i, v in scores.items() if i < k}, op) for k in B]
        for op in OPS
    }
    order = sorted(scores, key=lambda i: -aggregate(scores[i], "product").value)

    def win(i):
        return int(i is not None and pixels[i][0])

    return dict(
        seed=seed,
        n=n,
        context=context(seed),
        invalid=allow(False, aggregate([Grade(1)] * 4, "product")),
        demand=demand(seed),
        replay=replay,
        retained=[retention(seed, m) for m in (True, False)],
        generators=gen,
        ns=ns,
        pixels=pixels,
        times=times,
        winners=winners,
        delivery={op: list(map(win, v)) for op, v in winners.items()},
        retry=int(any(map(win, order[:2]))),
        oracle=int(any(map(win, order))),
    )


def records(number, run=False):
    if type(number) != int or not 1 <= number <= 99999:
        raise ValueError("run")
    root = BASE / "f12" / str(number)
    key = digest(
        encode(
            signature(
                [
                    "docs/f12-protocol.md",
                    "experiments/f12_core.py",
                    "experiments/f12_trial.py",
                    "experiments/b31_world.py",
                    "experiments/o1_art.py",
                    "experiments/i_studio.py",
                ]
            )
        )
    )
    rows = []
    with exclusive(root / "lock"):
        for i in range(48):
            p = root / f"{i}.z"
            tag = f"{key}.{i}"
            if run and not p.exists():
                save(p, tag, trial(2100000 + i))
            row = read(p, tag)
            assert row["seed"] == 2100000 + i
            rows.append(row)
    return key, rows


def review(number):
    key, rows = records(number)
    s = np.random.default_rng(2190000)
    idx = np.hstack([3 * s.integers(16, size=(10000, 16)) + j for j in range(3)])

    def ci(v):
        a = np.array(v)
        return [
            float(a.mean()),
            *np.quantile(a[idx].mean(axis=1), [0.005, 0.995]).tolist(),
        ]

    def ctx(r, j):
        return sum(x[0] == x[j] for x in r["context"])

    def diff(op):
        return sum(r["winners"][op][-1] != r["winners"]["product"][-1] for r in rows)

    def cells(m, j):
        return [r["generators"][m][-1][j] for r in rows]

    def delta(m, j):
        return ci(
            [
                (a - b) / (64 if j == 0 else 1)
                for a, b in zip(cells(m, j), cells("random", j))
            ]
        )

    a, b = map(median, zip(*(v for r in rows for v in r["times"])))

    def visual(r):
        x = np.array([v[2] for v in r["pixels"].values()]).reshape(-1, 64)
        return float(np.sqrt(2 * x.var(axis=0).mean()))

    return dict(
        key=key,
        blocks=len(rows),
        context_correct=[sum(ctx(r, j) for r in rows) for j in (1, 2, 4, 5)],
        F01=ci([(ctx(r, 1) - ctx(r, 2)) / 32 for r in rows]),
        F02=sum(x[1] == x[3] for r in rows for x in r["context"]),
        F03=diff("min"),
        F04=diff("weighted"),
        F05=sum(r["invalid"] for r in rows),
        F06=ci(
            [
                r["demand"]["utility"]["product"] - r["demand"]["utility"]["crisp"]
                for r in rows
            ]
        ),
        F07=sum(r["replay"] for r in rows),
        F08=ci([(a - b) / 14 for a, b in (r["retained"] for r in rows)]),
        retained=np.sum([r["retained"] for r in rows], axis=0).tolist(),
        F09=delta("walk", 1),
        F10=delta("aware", 0),
        F11=ci(
            [r["delivery"]["product"][-1] - r["delivery"]["product"][4] for r in rows]
        ),
        F12=[a, b, a / b],
        valid_pixels=sum(len(r["pixels"]) for r in rows),
        visual_rms=mean(map(visual, rows)),
        utility={
            op: mean(r["demand"]["utility"][op] for r in rows)
            for op in OPS + ["direct"]
        },
        delivery={
            op: np.sum([r["delivery"][op] for r in rows], axis=0).tolist() for op in OPS
        },
        retry=sum(r["retry"] for r in rows),
        oracle=sum(r["oracle"] for r in rows),
        generators={
            m: dict(
                totals=np.sum(
                    [[v[:3] for v in r["generators"][m]] for r in rows], axis=0
                ).tolist(),
                median_ns=median(r["ns"][m] for r in rows),
                first=median(r["generators"][m][-1][3] or 65 for r in rows),
            )
            for m in METHODS
        },
    )
