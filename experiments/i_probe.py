"""Exploratory paired replay on consulted tasks. Separate checkpoints."""

import json, random, sys
from i_study import (
    HOME,
    key,
    read,
    guard,
    exclusive,
    save,
    operational,
    pool,
    timed,
    build,
    svg,
    send,
    judge,
    digest,
)
from i_review import totals
from e42_local import Meter
from i_studio import GOLD, RED


def analytic(g):
    cost = {}
    cs = timed(cost, "generation", pool, g)

    def choose():
        return next(
            (
                j
                for j, c in enumerate(cs)
                if c["front"]
                and c["ink"] in (GOLD, RED)
                and c["radius"] >= g["min_radius"]
            ),
            0,
        )

    i = timed(cost, "choice", choose)
    b = timed(cost, "encode", svg, timed(cost, "build", build, g, cs[i]))
    name, b = timed(cost, "publication", send, g, b)
    return dict(
        file=name,
        sha=digest(b),
        index=i,
        verdict=timed(cost, "verify", judge, g, b),
        cost=cost,
    )


def run(n):
    guard()
    pin = key() + digest(open(__file__, "rb").read().replace(b"\r\n", b"\n"))
    m = Meter()
    data = []
    try:
        for j in range(24):
            g = read(HOME / f"i-run-1-{j}.bin", key())["goal"]
            path = HOME / f"probe-{n}-{j}.bin"
            with exclusive(path.with_suffix(".lock")):
                if not path.exists():
                    pair = {}
                    for policy in random.Random(91 + j).sample(
                        ["analytical", "combined"], 2
                    ):
                        meta, row = m.observe(
                            None,
                            lambda: (
                                analytic(g)
                                if policy == "analytical"
                                else operational(g, policy)
                            ),
                        )
                        if "error" in row:
                            raise ValueError(row)
                        meta.pop("samples")
                        pair[policy] = dict(meter=meta, row=row)
                    save(path, pin, pair)
                pair = read(path, pin)
                for item in pair.values():
                    r = item["row"]
                    b = (HOME / r["file"]).read_bytes()
                    if digest(b) != r["sha"] or judge(g, b) != r["verdict"]:
                        raise ValueError("invalid replay")
                data.append(pair)
    finally:
        m.close()
    print(
        json.dumps(
            {
                p: dict(
                    totals([d[p] for d in data]),
                    wins=sum(d[p]["row"]["verdict"]["valid"] for d in data),
                )
                for p in pair
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run(int(sys.argv[1]))
