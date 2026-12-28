"""Paired simulations and physical accounting on a bounded controller."""

import math, tracemalloc
from time import perf_counter_ns as now
from env_trial import pin as previous, measure
from m314_store import encode, digest, save, read, signature, exclusive
from o1_ports import HOME, guard
from b31_world import DOMAINS, REGIMES, trajectory, score, stream
from b31_policy import Agent, bucket, ARMS

N = 512


def key():
    return digest(
        encode(
            [
                previous(),
                signature(
                    [
                        "experiments/b31_" + m + ".py"
                        for m in ("world", "policy", "trial")
                    ]
                ),
            ]
        )
    )


def path(n, j):
    return HOME / f"persistence-{n}-{j}.bin"


def fit(dom, seed):
    bins = [[1, 2] for _ in range(4)]
    for j, reg in enumerate(REGIMES):
        rows = trajectory(dom, reg, seed + j, N)
        agent = Agent(dom, "period5", N, seed + 40 + j)
        for i, t in enumerate(rows):
            if agent.request(i, t["task"][0]):
                agent.update(i, t["ref"])
            a = bucket(i - agent.last if agent.last is not None else i + 1)
            bins[a][0] += int(score(dom, t, agent.action))
            bins[a][1] += 1
    return [s / n for s, n in bins]


def loss(q, y):
    return -math.log(max(0.000001, min(0.999999, q if y else 1 - q)))


def play(dom, rows, name, seed, cal, history=(1, 40), forced=False, trace=False):
    agent = Agent(dom, name, len(rows), seed, history)
    ok = probes = errors = high = bad = missed = longest = run = contradictions = (
        missing
    ) = 0
    ll = [0.0] * 5
    bs = [0.0] * 5
    bins = [[0.0, 0, 0] for _ in range(5)]
    beliefs = []
    actions = []
    log = []
    ticks = updates = corrected = unnecessary = 0
    qsum = 0
    shock_count = shock_q = shock_win = quiet_q = 0
    for i, t in enumerate(rows):
        start = now()
        wish = agent.request(i, t["task"][0])
        ask = i % 10 == 0 if forced else wish
        ticks += now() - start
        before = agent.action
        change = False
        if ask:
            probes += 1
            start = now()
            change = agent.update(i, t["ref"])
            updates += now() - start
            contradictions += int(change)
            missing += int(not t["ref"])
        a = agent.action
        q = agent.confidence(i, cal)
        qsum += q
        # Private evaluation starts here. No feedback is returned.
        good = score(dom, t, a)
        if ask:
            old = score(dom, t, before)
            unnecessary += int(old)
            corrected += int(good) - int(old)
        actions.append(round(a, 6))
        beliefs.append(abs(a - t["h"]) < (0.5 if dom == "art" else 0.35))
        ok += good
        run = 0 if good else run + 1
        longest = max(longest, run)
        if t["shock"]:
            shock_count += 1
            shock_q += q
            shock_win += int(good)
        else:
            quiet_q += q
        age = i - agent.last if agent.last is not None else i + 1
        baseline = 1.0 if agent.last is not None else 0.8584905660377359
        for j, v in enumerate(
            [baseline, min(baseline, 0.95), cal[0], cal[bucket(age)], q]
        ):
            ll[j] += loss(v, good)
            bs[j] += (v - good) ** 2
        b = bins[int(q * 5)]
        b[0] += q
        b[1] += int(good)
        b[2] += 1
        high += int(q >= 0.8)
        bad += int(q >= 0.8 and not good)
        missed += int(q < 0.8 and good)
        if trace:
            log.append(
                dict(
                    tick=i,
                    requested=wish,
                    probe=ask,
                    evidence=t["ref"] if ask else None,
                    previous=before,
                    action=a,
                    revision=change,
                    age=age,
                    confidence=q,
                    hazard=agent.risk(),
                    verified=good,
                    lab_only=[t["h"], t["end"]],
                )
            )
    jump = next(
        (i for i, t in enumerate(rows) if i and t["h"] != rows[i - 1]["h"]), None
    )
    delay = (
        None
        if jump is None
        else next(
            (i - jump for i in range(jump, len(rows)) if beliefs[i]), len(rows) - jump
        )
    )
    return dict(
        ok=ok,
        probes=probes,
        contradictions=contradictions,
        missing=missing,
        longest=longest,
        loss=ll,
        brier=bs,
        bins=bins,
        high=high,
        bad=bad,
        missed=missed,
        delay=delay,
        corrected=corrected,
        unnecessary=unnecessary,
        decision_ns=ticks,
        update_ns=updates,
        hazard=agent.risk(),
        confidence=qsum,
        shock=[shock_count, shock_q, shock_win, quiet_q],
        trail_bytes=len(encode(list(agent.trail))),
        allocation=len(agent.schedule),
        actions=digest(encode(actions)),
        trace=log,
    )


def physical(dom, rows, name, seed, cal):
    # Re-execute the online path without offline scoring and counterfactual bookkeeping.
    agent = Agent(dom, name, len(rows), seed)
    actions = []
    for i, t in enumerate(rows):
        if agent.request(i, t["task"][0]):
            agent.update(i, t["ref"])
        actions.append(round(agent.action, 6))
        agent.confidence(i, cal)
        score(dom, t, agent.action)
    return digest(encode(actions))


def run(n, pilot=False):
    from e42_local import Meter

    guard()
    pin = key()
    m = Meter()
    try:
        with exclusive(path(n, "lock")):
            cp = path(n, "cal")
            if not cp.exists():
                save(
                    cp,
                    pin,
                    {
                        d: measure(
                            m, fit, d, 510000 + 100 * k if pilot else 520000 + 100 * k
                        )
                        for k, d in enumerate(DOMAINS)
                    },
                )
            cal = read(cp, pin)
            tracemalloc.start()
            play(
                "art",
                trajectory("art", "stable", 510990, N),
                "adaptive",
                510999,
                cal["art"]["data"],
            )
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            for j in range(1 if pilot else 16):
                dest = path(n, j)
                if dest.exists():
                    read(dest, pin)
                    continue
                block = {}
                for k, d in enumerate(DOMAINS):
                    fits = cal[d]["data"]
                    cells = {}
                    for z, reg in enumerate(REGIMES):
                        seed = (511000 if pilot else 530000) + j * 1000 + k * 100 + z
                        rows = trajectory(d, reg, seed, N)
                        agent_seed = seed + 100000
                        vals = {p: play(d, rows, p, agent_seed, fits) for p in ARMS}
                        cells[reg] = dict(
                            seed=seed, environment=digest(encode(rows)), policies=vals
                        )

                    def time_arms(p):
                        for _ in range(5):
                            result = [
                                physical(d, x, p, cells[reg]["seed"] + 100000, fits)
                                for reg, x in worlds.items()
                            ]
                        return result

                    worlds = {
                        reg: trajectory(d, reg, cells[reg]["seed"], N)
                        for reg in REGIMES
                    }
                    times = {}
                    for p in stream(j + 54, "order").sample(ARMS, len(ARMS)):
                        timed = measure(m, time_arms, p)
                        if timed["data"] != [
                            v["policies"][p]["actions"] for v in cells.values()
                        ]:
                            raise ValueError("replay")
                        times[p] = timed["meter"]
                    block[d] = dict(cells=cells, times=times)
                save(dest, pin, dict(block=block, peak=peak))
    finally:
        m.close()
    print("completed", n, pin)
