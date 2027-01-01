# SPDX-License-Identifier: MPL-2.0
"""Public schedule. Worker retains no state between requests."""

import json
import subprocess
from pathlib import Path
from lg4 import pack, require

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "target/release/examples/investigate.exe"
METHODS = "strata boundary pair triple property mutation coverage novelty uncertainty tree disagree irrelevant constraint sensitivity impact".split()
GRID = [1, 4, 16, 32, 64, 128, 256, 1024]
DIRECT = (1, 6)
OPEN = (1, 2, 3, 4, 5, 6, 9, 10, 11, 12)
PLAN = {"Smoke": (2, 1), "Standard": (16, 2), "Comprehensive": (128, 2)}


class Worker:
    def __enter__(self):
        self.proc = subprocess.Popen(
            [str(BIN)], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        )
        return self

    def __exit__(self, *args):
        self.proc.stdin.close()
        self.proc.stdout.close()
        require(self.proc.wait(timeout=15) == 0, "worker failure")

    def run(self, jobs):
        self.proc.stdin.write(pack(jobs) + b"\n")
        self.proc.stdin.flush()
        rows = json.loads(self.proc.stdout.readline())
        require(len(rows) == len(jobs))
        return rows


def job(
    seed,
    d,
    p,
    n,
    policy,
    rate=1000,
    budget=64,
    source="sensor",
    heavy=False,
    cap=100000,
    trace=False,
):
    return dict(
        seed=seed,
        d=d,
        p=p,
        n=n,
        policy=policy,
        rate=rate,
        budget=budget,
        source=source,
        heavy=heavy,
        cap=cap,
        trace=trace,
    )


def cases(seed, champion=None):
    import random

    jobs = []
    for d in range(4):
        for p in range(13):
            # Paired width independent of passive prevalence. Development excludes
            # wide combinations. A new seed changes both target and candidate stream.
            n = ([8, 10] if champion is None else [8, 12, 19, 25])[
                (seed + d + p) % (2 if champion is None else 4)
            ]
            world = seed * 100 + d * 13 + p

            def add(group, policy, **kw):
                jobs.append((group, job(world, d, p, n, policy, **kw)))

            for m in METHODS + ["ami", "random", "passive", "oracle"]:
                add(
                    "main",
                    m,
                    trace=champion is not None and m == "ami" and d == seed % 4,
                )
            if champion is None:
                continue
            if p in OPEN:
                for m in ["ami", champion, "passive", "random"]:
                    add("cost", m, cap=64)
                for m in ["ami", champion]:
                    add("heavy", m, heavy=True)
                for src in ["self", "shared", "noisy", "complement", "sensor"]:
                    add("bias", "ami", source=src)
            if p == 1:
                for m in ["fork-ami", "fork-disagree", "fork-random"]:
                    add("fork", m)
            if p in (1, 2, 4, 6, 9, 10):
                for kind in "iid cluster shift horizon rare shared edge over analytic simulation stump none".split():
                    add("prediction", "forecast-" + kind)
            if p in DIRECT:
                for rate in (2, 10, 100, 1000, 10000):
                    for budget in GRID:
                        for m in ["passive", "random", champion, "ami"]:
                            add("curve", m, rate=rate, budget=budget)
                for b in (2048, 4096, 8192):
                    add("curve", "passive", budget=b)
            if p in (2, 3, 5, 7, 8, 9, 10, 11, 12):
                for rate in (2, 10, 100, 1000, 10000):
                    for m in ["passive", "ami", champion]:
                        add("contrast", m, rate=rate)
        # Tiny exhaustive control, all 1000 assignments of three nuisance knobs.
        if champion:
            jobs.append(
                ("tiny", job(seed * 100 + 60 + d, d, 3, 6, "enumerate", budget=1000))
            )
    random.Random(seed).shuffle(jobs)
    return jobs


def tournament():
    import time

    t = time.perf_counter()
    ranks = {m: [] for m in METHODS + ["ami", "passive", "random"]}
    with Worker() as worker:
        for seed in range(3801, 3809):
            jobs = cases(seed)
            for (_, j), r in zip(jobs, worker.run([j for _, j in jobs])):
                if j["p"] in OPEN and j["policy"] in ranks:
                    ranks[j["policy"]].append(int(r["recovered"]))
    print(sorted([(sum(v), m, len(v)) for m, v in ranks.items()], reverse=True))
    print("seconds", time.perf_counter() - t)


if __name__ == "__main__":
    tournament()
