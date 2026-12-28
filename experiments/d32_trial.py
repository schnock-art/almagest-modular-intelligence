"""I3.2 local developmental interventions on the frozen I3.1b controller."""

from decimal import Decimal
import math
from b31_trial import (
    Agent,
    trajectory,
    score,
    stream,
    fit,
    key,
    digest,
    encode,
    signature,
    measure,
    HOME,
    guard,
    exclusive,
    save,
    read,
)

DOMS = ("art", "measure")
CELLS = ("stable", "volatile", "intermittent", "recurring", "biased")
SCHOOLS = {"A": [0.001] * 4, "W": [0.35] * 4, "R": [0.001, 0.35] * 2, "X": [0.5] * 4}
BASE = (1, 40)


def educate(b, k):
    rng = stream(800000 + 1000 * b, "school-" + k)
    return (sum(rng.random() < p for p in SCHOOLS[k] for _ in range(32)), 128)


def snapshot(a, origin):
    payload = ["development.v1", a.dom, origin, a.events, a.exposure, a.action, a.last]
    return payload, digest(encode(payload))


def install(a, record, part="all"):
    p, check = record
    if (
        check != digest(encode(p))
        or p[:2] != ["development.v1", a.dom]
        or not p[2]
        or part not in ("all", "counts", "belief")
    ):
        raise ValueError("incompatible development record")
    e, t, x, i = p[3:]
    if not (
        0 <= e <= t <= 10000
        and 0 <= x <= 3
        and (i is None or type(i) is int and 0 <= i < 512)
    ):
        raise ValueError("invalid history")
    if part != "belief":
        a.events, a.exposure = e, t
    if part != "counts":
        a.action, a.last = x, i
    return a


def run(a, rows, cal, start=0, forced=None):
    initial = a.revisions
    log = []
    tape = {}
    delay = None
    jump = None
    for j, r in enumerate(rows):
        i = start + j
        wish = a.request(i, r["task"][0])
        ask = wish if forced is None else j in forced
        if ask:
            tape[j] = r["ref"]
            a.update(i, tape[j])
        q = a.confidence(i, cal)
        ok = int(score(a.dom, r, a.action))
        if r["h"] == 3 and jump is None:
            jump = j
        if jump is not None and delay is None and abs(a.action - 3) <= 0.45:
            delay = j - jump
        log.append(
            [
                int(ask),
                int(wish),
                int(ask and bool(tape[j])),
                q,
                ok,
                (q - ok) ** 2,
                a.revisions,
                a.action,
                a.risk(),
                int(i in a.schedule),
            ]
        )

    def window(lo, hi):
        x = log[lo:hi]
        return dict(
            zip(
                ("actual", "desired", "accepted", "confidence", "success", "brier"),
                [sum(v) / len(x) for v in list(zip(*x))[:6]],
            ),
            revision=(x[-1][6] - (log[lo - 1][6] if lo else initial)) / len(x),
            floor=sum(v[9] for v in x) / len(x),
        )

    return dict(
        first=window(0, 128),
        late=window(384, 512),
        whole=window(0, 512),
        delay=delay if delay is not None else 512 - jump if jump is not None else None,
        censored=jump is not None and delay is None,
        state=[a.events, a.exposure, a.action, a.last],
        trace=digest(encode(log)),
        samples=[log[j] for j in (0, 127, 255, 383, 511)],
    ), tape


def replay(d, tape, h=BASE):
    a = Agent(d, "adaptive", 0, 0, h)
    for i, r in sorted(tape.items()):
        a.update(i, r)
    return a


def release(a, seed, rows, cal, start=512):
    a.schedule = {start + i for i in Agent(a.dom, "adaptive", 512, seed).schedule}
    a.revisions = 0
    return run(a, rows, cal, start)[0]


def convergence(d, h, s, seed, rows, cal):
    ref = [0] * 3 if d == "art" else [[0, 40, 90]] * 3
    a = Agent(d, "adaptive", 512 * s + 1, seed, h)
    wishes = []
    track = []
    for i in range(512 * s + 1):
        wishes.append(int(a.request(i, "warm")))
        if i % s == 0:
            a.update(i, ref)
            if i % 100 == 0 and 0 < i <= 1000:
                track.append(a.events)
    k = Decimal(".98") ** 512
    assert math.isclose(a.events, float(k * h[0]), abs_tol=1e-13)
    assert math.isclose(a.exposure, float(k * h[1] + (1 - k) * 50 * s), rel_tol=1e-13)
    return dict(
        first=sum(wishes[:128]) / 128,
        late=sum(wishes[-128:]) / 128,
        actual=513 / len(wishes),
        track=track,
        state=[a.events, a.exposure],
        release=release(a, seed + 1, rows, cal, len(wishes)),
    )


def panel(b, d, cal):
    seed = 800000 + 1000 * b + 400 * DOMS.index(d)
    h = {k: educate(b, k) for k in SCHOOLS}
    h["E"] = BASE
    rows = trajectory(d, "abrupt", seed, 512)
    future = trajectory(d, "abrupt", seed + 1, 512)

    def fresh(k, offset=100):
        return Agent(d, "adaptive", 512, seed + offset, h[k])

    out = {}
    tapes = {}
    records = {}
    for k in h:
        a = fresh(k)
        free, tapes[k] = run(a, rows, cal)
        records[k] = snapshot(a, f"{b}-{k}")
        out[k] = dict(history=h[k], free=free, record=records[k])
    for k in "AW":
        other = "W" if k == "A" else "A"
        v = out[k]
        a = fresh(k)
        v["forced"], common = run(a, rows, cal, forced=range(0, 512, 10))

        def follow(x, offset=101, start=512):
            return release(x, seed + offset, future, cal, start)

        v["short"] = follow(a)
        v["reset"] = follow(replay(d, common))
        v["long"] = {
            str(s): convergence(d, h[k], s, seed + 102, future, cal) for s in (2, 10)
        }
        t = tapes[k]
        n = len(t)
        rng = stream(seed, "matched-" + k)
        for name, tape in dict(
            own=t,
            peer=tapes[other],
            reverse=dict(zip(t, reversed(list(t.values())))),
            random={i: rows[i]["ref"] for i in rng.sample(range(512), n)},
            period={
                int((i + 0.5) * 512 / n): rows[int((i + 0.5) * 512 / n)]["ref"]
                for i in range(n)
            },
        ).items():
            v[name] = follow(replay(d, tape))
        v["passive"] = follow(replay(d, t, h[k]))
        v["recent"] = follow(
            replay(
                d,
                {
                    **t,
                    **{512 + i: r for i, r in enumerate(list(common.values())[-16:])},
                },
            ),
            start=528,
        )
        v["coins"] = run(fresh(k, 110), rows, cal)[0]
        for name, source, part in [
            ("keep", k, "all"),
            ("counts", other, "counts"),
            ("belief", other, "belief"),
            ("full", other, "all"),
            ("empty", "E", "all"),
            ("irrelevant", "X", "all"),
            ("restore", k, "all"),
        ]:
            a = install(fresh(k), records[k])
            if name == "restore":
                install(a, records[other])
            v[name] = follow(install(a, records[source], part))
        assert v["passive"] == v["keep"] == v["restore"]
    assert out["A"]["reset"] == out["W"]["reset"]
    assert out["A"]["full"] == out["W"]["keep"] and out["W"]["full"] == out["A"]["keep"]
    out["E"]["long"] = {
        str(s): convergence(d, BASE, s, seed + 102, future, cal) for s in (2, 10)
    }
    for j, name in enumerate((*CELLS, "shift")):
        world = (
            trajectory(d, name, seed + 10 + j, 512)
            if name != "shift"
            else trajectory(d, "stable", seed + 20, 256)
            + trajectory(d, "biased", seed + 21, 256)
        )
        for k in "AWRP":
            a = (
                fresh(k, 120 + j)
                if k != "P"
                else Agent(d, "period10", 512, seed + 120 + j)
            )
            out.setdefault(k, {})[name] = run(a, world, cal)[0]
    return out


def path(n, b):
    return HOME / f"development-{n}-{b}.bin"


def pin():
    return digest(
        encode([key(), signature(["experiments/d32_trial.py", "docs/i32-protocol.md"])])
    )


def study(n):
    from e42_local import Meter

    guard()
    p = pin()
    with exclusive(path(n, "lock")):
        m = Meter()
        try:
            if not path(n, "cal").exists():
                save(
                    path(n, "cal"),
                    p,
                    {d: fit(d, 720000 + 1000 * j) for j, d in enumerate(DOMS)},
                )
            cal = read(path(n, "cal"), p)
            for b in range(48):
                f = path(n, b)
                if not f.exists():
                    save(
                        f, p, measure(m, lambda: {d: panel(b, d, cal[d]) for d in DOMS})
                    )
                read(f, p, verify_only=True)
        finally:
            m.close()
    print("48 complete", p)
