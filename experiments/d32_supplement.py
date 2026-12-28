"""Post-run sensitivity, exact clean reset, exhibition and complete checkpoint replay."""

import sys
from decimal import Decimal
from pathlib import Path
from b31_world import flower, visual_check
from b31_policy import decode
import d32_trial as t
from i_study import send


def gallery(write):
    base = Path(__file__).resolve().parents[1] / "docs/i32-gallery"
    rows = t.trajectory("art", "abrupt", 800000, 512)
    for k in "AW":
        a = t.Agent("art", "adaptive", 512, 800100, t.educate(0, k))
        for i, r in enumerate(rows):
            if a.request(i, "warm"):
                a.update(i, r["ref"])
            if i in (230, 234, 261):
                b = flower(a.action)
                if write:
                    base.mkdir(exist_ok=True)
                    _, actual = send(["development", k, i], b)
                    with (base / f"{k}-{i}.svg").open("xb") as f:
                        f.write(actual)
                assert (base / f"{k}-{i}.svg").read_bytes() == b
                assert visual_check(b, r["end"]) == (i != 234 or k == "W")


def precise(d, seed, h, s, rows):
    w = Decimal(".98") ** 512
    e = w * h[0]
    n = w * h[1] + (1 - w) * 50 * s
    last = -1
    x = 0
    rng = t.stream(seed + 103, "agent")
    total = 0
    for i, r in enumerate(rows):
        p = min(Decimal(".5"), max(Decimal(".0005"), (e + Decimal(".5")) / (n + 1)))
        if rng.random() < 0.02 or (1 - p) ** (i - last) <= Decimal(".68"):
            total += 1
            y = decode(d, r["ref"])
            if y is not None:
                e = Decimal(".98") * e + int(abs(y - x) > 0.45)
                n = Decimal(".98") * n + i - last
                last, x = i, y
    return total


def check(n):
    pin = t.pin()
    cal = t.read(t.path(n, "cal"), pin)
    for b in range(48):
        stored = t.read(t.path(n, b), pin)["data"]
        for j, d in enumerate(t.DOMS):
            block = stored[d]
            assert t.encode(t.panel(b, d, cal[d])) == t.encode(block)
            seed = 800000 + 1000 * b + 400 * j
            future = t.trajectory(d, "abrupt", seed + 1, 512)
            for s in (2, 10):
                for k in "AW":
                    v = block[k]
                    assert (
                        precise(d, seed, v["history"], s, future)
                        == v["long"][str(s)]["release"]["whole"]["actual"] * 512
                    )
                    reset = t.convergence(d, t.BASE, s, seed + 102, future, cal[d])
                    assert reset == block["E"]["long"][str(s)]
    print("Reproduced 96 panels, 384 decimal release counts and stock resets")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    gallery("--publish" in sys.argv)
    check(int(sys.argv[1]))
