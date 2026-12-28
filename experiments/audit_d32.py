"""Second implementation of the sampling boundary and descendant reset."""

import sys, math
from decimal import Decimal
import numpy as np
import d32_trial as t
from b31_policy import decode


def verify(d, rows, seed, counts, start=0, belief=(0, None), forced=False):
    rng = t.stream(seed, "agent")
    e, n = counts
    x, last = belief
    log = []
    tape = []
    for j, r in enumerate(rows):
        i = start + j
        floor = rng.random() < 0.02
        p = min(0.5, max(0.0005, (e + 0.5) / (n + 1)))
        wish = floor or last is None or (i - last) * math.log1p(-p) <= math.log(0.68)
        ask = j % 10 == 0 if forced else wish
        if ask and r["ref"]:
            y = decode(d, r["ref"])
            if last is not None:
                e = 0.98 * e + (abs(y - x) > 0.45)
                n = 0.98 * n + (i - last)
            x, last = y, i
            tape.append((i, y))
        log.append((int(ask), int(wish), int(t.score(d, r, x))))
    return log, tape, [e, n, x, last]


def compare(v, result):
    log, tape, state = result
    assert v["state"] == state
    for k, s in [("first", log[:128]), ("late", log[-128:]), ("whole", log)]:
        for f, val in zip(("actual", "desired", "success"), zip(*s)):
            assert v[k][f] == sum(val) / len(val)
    return tape


def rebuilt(tape):
    e, n = 1, 40
    for (i, x), (j, y) in zip(tape, tape[1:]):
        e = 0.98 * e + int(abs(y - x) > 0.45)
        n = 0.98 * n + (j - i)
    return (e, n), tape[-1][::-1]


def boundary(seed, h, s, v):
    rng = t.stream(seed, "agent")
    bits = []
    for i in range(512 * s + 1):
        floor = rng.random() < 0.02
        if not i:
            bits.append(1)
            continue
        age = (i - 1) % s + 1
        weight = Decimal(".98") ** ((i - age) // s)
        e = weight * h[0]
        n = weight * h[1] + (1 - weight) * 50 * s
        risk = max(Decimal(".0005"), min(Decimal(".5"), (e + Decimal(".5")) / (n + 1)))
        bits.append(int(floor or (1 - risk) ** age <= Decimal(".68")))
    assert v["first"] == sum(bits[:128]) / 128 and v["late"] == sum(bits[-128:]) / 128
    assert v["actual"] == 513 / len(bits)


def audit(n):
    pin = t.pin()
    blocks = []
    for b in range(48):
        block = t.read(t.path(n, b), pin)["data"]
        blocks.append(block)
        for j, d in enumerate(t.DOMS):
            seed = 800000 + b * 1000 + j * 400
            rows = t.trajectory(d, "abrupt", seed, 512)
            future = t.trajectory(d, "abrupt", seed + 1, 512)
            a = block[d]
            for k in "AWE":
                v = a[k]
                for s in (2, 10):
                    boundary(seed + 102, v["history"], s, v["long"][str(s)])
                if k == "E":
                    continue
                h = v["history"]
                rng = t.stream(800000 + 1000 * b, "school-" + k)
                assert h == [
                    sum(
                        rng.random() < (0.001 if k == "A" else 0.35) for _ in range(128)
                    ),
                    128,
                ]
                for forced in (False, True):
                    source = v["forced" if forced else "free"]
                    tape = compare(
                        source, verify(d, rows, seed + 100, h, forced=forced)
                    )
                    state = source["state"]
                    compare(
                        v["short" if forced else "keep"],
                        verify(d, future, seed + 101, state[:2], 512, state[2:]),
                    )
                    base, belief = rebuilt(tape)
                    compare(
                        v["reset" if forced else "own"],
                        verify(d, future, seed + 101, base, 512, belief),
                    )
                assert v["keep"] == v["restore"] == v["passive"]
                other = a["W" if k == "A" else "A"]
                assert (
                    v["full"] == other["keep"]
                    and v["reset"] == other["reset"]
                    and v["peer"] == other["own"]
                )
                compare(
                    v["counts"],
                    verify(
                        d,
                        future,
                        seed + 101,
                        other["free"]["state"][:2],
                        512,
                        v["free"]["state"][2:],
                    ),
                )
            for m in t.CELLS:
                world = t.trajectory(d, m, seed + 10 + t.CELLS.index(m), 512)
                for k in "AWR":
                    compare(
                        a[k][m],
                        verify(
                            d, world, seed + 120 + t.CELLS.index(m), a[k]["history"]
                        ),
                    )

    def feature(i, k):
        return np.mean([blocks[i][d][k]["free"]["first"]["actual"] for d in t.DOMS])

    train = np.array([feature(i, k) for i in range(24) for k in "AW"])
    test = np.array([feature(i, k) for i in range(24, 48) for k in "AW"])
    rng = np.random.default_rng(739000)
    hits = []
    for _ in range(2000):
        x = rng.permutation(train)
        hits.append(
            np.mean(
                np.argmin(abs(test[:, None] - [x[::2].mean(), x[1::2].mean()]), axis=1)
                == np.arange(48) % 2
            )
        )
    print(
        "48 paired blocks verified. Exploratory block-averaged shuffle mean, perfect fraction",
        np.mean(hits),
        np.mean(np.array(hits) == 1),
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    audit(int(sys.argv[1]))
