"""Private paired environments. Policy receives only a task and a reference callback."""

import random
import tracemalloc
from time import perf_counter_ns as now

from env_lab import execute, probe, task
from env_policy import STATES, recall, resolve
from j_trial import key as old_key
from j_trial import measure
from m314_store import digest, encode, exclusive, read, save, signature
from o1_ports import HOME, guard

DOMAINS = ("art", "measure")
ARMS = "passive fixed full single random robust_span active cost cautious blank".split()
TIMES = "fresh permanent periodic reactive".split()


def pin():
    return digest(
        encode(
            [
                old_key(),
                signature(
                    ["experiments/env_" + n + ".py" for n in ("lab", "policy", "trial")]
                ),
            ]
        )
    )


def path(n, label):
    return HOME / f"env-{n}-{label}.bin"


def learn(seed):
    rng = random.Random(seed)
    counts = [1] * 6
    records = []
    t = task("measure", "absolute", seed)
    for _ in range(100):
        h = (0, 0) if rng.random() < 0.93 else rng.choice(STATES[1:])
        obs = [probe(t, h, q) for q in ("zero", "span")]
        records.append(obs)
        counts[STATES.index(tuple(obs))] += 1
    return dict(records=records, prior=[v / sum(counts) for v in counts])


def cases(domain, seed):
    for kind in ("absolute", "relative"):
        t = task(domain, kind, seed)
        x = random.Random(seed + 42).choice([6, 12])
        for label, ref, end in [
            ("clean", (0, 0), (0, 0)),
            ("offset", (x, 0), (x, 0)),
            ("gain", (0, 1), (0, 1)),
            ("both", (x, 1), (x, 1)),
            ("hidden", (0, 0), (6, 1)),
            ("novel", (6, 2), (6, 2)),
            ("announced", (x, 1), (x, 1)),
            ("warning", (0, 0), (0, 0)),
            ("shock", (0, 0), (6, 1)),
        ]:
            info = dict(t)
            if label == "announced":
                info["declared"] = {"zero": x}
            if label in ("warning", "shock"):
                info["volatile"] = True
            yield info, label, ref, end


def decide(t, h, prior, p, coin, initial=None):
    return resolve(t, prior, p, lambda q: probe(t, h, q), coin, initial)


def batch(domain, seed, prior, p, persist):
    rows = []
    for i, (t, label, h, end) in enumerate(cases(domain, seed)):
        chosen = decide(t, h, prior, p, seed + i // 9)
        stamp = digest(encode(chosen))
        result = execute(
            t, chosen["action"], end, persist and p == "active" and i in (0, 3, 4)
        )
        rows.append(dict(t=t, label=label, decision=chosen, stamp=stamp, result=result))
    return rows


def sequence(domain, seed, prior, policy):
    history = None
    changes = []
    previous = False
    # Stable start, abrupt change, return, gradual offset ramp and intermittent shock.
    for tick, h in enumerate(
        [(0, 0)] * 4 + [(6, 1)] * 4 + [(0, 0)] * 3 + [(6, 0), (12, 0), (0, 0), (0, 0)]
    ):
        t = task(domain, "absolute", seed + tick)
        start = now()
        reuse = recall(history, policy, tick, previous)
        cached = history["values"] if reuse else None
        overhead = now() - start
        d = decide(t, h, prior, "passive" if reuse else "active", seed, cached)
        start = now()
        if not reuse:
            history = dict(
                time=tick,
                values={a["test"]: a["value"] for a in d["tests"]},
                root=d["goal"],
            )
        overhead += now() - start
        delivered = (0, 1) if tick == 14 else h
        r = execute(t, d["action"], delivered, False)
        # Online signal is a separate reference sentinel, never the final evaluator.
        start = now()
        previous = False
        if policy == "reactive":
            q = "span" if tick % 2 else "zero"
            previous = probe(t, h, q) != history["values"].get(q)
        sentinel = now() - start
        changes.append(
            dict(
                tick=tick,
                age=tick - history["time"],
                reused=reuse,
                signal=previous,
                ok=r["ok"],
                action=d["action"],
                confidence=d["confidence"],
                probes=len(d["tests"]) + int(policy == "reactive"),
                probe_ns=d["probe_ns"],
                sentinel_ns=sentinel,
                cache_ns=overhead,
                state_bytes=len(encode(history)),
            )
        )
    return changes


def histories(seed):
    # Identical updating rule. Two prehistories differ only in sampled transition frequency.
    out = {}
    for name, chance in [("stable", 0.01), ("volatile", 0.75)]:
        rng = random.Random(seed + 77)
        switches = sum(rng.random() < chance for _ in range(40))
        out[name] = [switches, 40]
    return out


def developmental(domain, seed):
    histories_in = histories(seed)
    results = {}
    for name in ("stable", "volatile", "restore"):
        count, total = histories_in["stable" if name == "restore" else name]
        rows = []
        rng = random.Random(seed + 47)
        for tick in range(12):
            t = task(domain, "absolute", seed + tick)
            h = rng.choice(STATES[1:]) if rng.random() < 0.35 else (0, 0)
            risk = (count + 1) / (total + 2)
            prior = [1 - risk] + [risk / 5] * 5
            d = decide(t, h, prior, "cost", seed)
            r = execute(t, d["action"], h, False)
            rows.append([d["before"]["confidence"], len(d["tests"]), r["ok"]])
            if d["tests"]:
                total += 1
                count += int(any(q["value"] for q in d["tests"]))
        results[name] = rows
    return results


def repeat(fn, domain, *args):
    for _ in range(20 if domain == "measure" else 1):
        result = fn(domain, *args)
    return result


def run(n, pilot=False):
    from e42_local import Meter

    guard()
    token = pin()
    meter = Meter()
    try:
        root = path(n, "history")
        with exclusive(path(n, "lock")):
            if not root.exists():
                save(root, token, measure(meter, learn, 410001 if pilot else 420001))
            prior = read(root, token)["data"]["prior"]
            tracemalloc.start()
            batch("art", 410002, prior, "active", False)
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            for i in range(1 if pilot else 32):
                dest = path(n, i)
                if dest.exists():
                    read(dest, token)
                    continue
                seed = 410010 if pilot else 430000 + 100 * i
                d = dict(peak=peak, seed=seed)
                for domain in DOMAINS:
                    rng = random.Random(seed)
                    arms = {
                        p: measure(meter, repeat, batch, domain, seed, prior, p, False)
                        for p in rng.sample(ARMS, len(ARMS))
                    }
                    controls = batch(domain, seed, prior, "active", True)
                    memory = {
                        p: measure(meter, repeat, sequence, domain, seed + 20, prior, p)
                        for p in rng.sample(TIMES, len(TIMES))
                    }
                    d[domain] = dict(
                        arms=arms,
                        control=controls,
                        memory=memory,
                        development=developmental(domain, seed + 50),
                    )
                save(dest, token, d)
    finally:
        meter.close()
    print("completed", n, token)
