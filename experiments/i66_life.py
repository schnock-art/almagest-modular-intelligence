# SPDX-License-Identifier: MPL-2.0
"""Closed passive wire. Each new recipient gets bytes and local readings only."""

import json
import zlib
from random import Random
from collections import Counter
from time import perf_counter_ns

POLICIES = (
    "none procedure conclusion observations provenance rich dependency archive "
    "append random reservoir compressed recent rare frequency cost persistent "
    "unlimited memory pooled branches loss"
).split()
NAMES = "Iris Linden Willow Rowan Hazel".split()
LIMIT = 1024


def encode(x):
    return json.dumps(x, separators=(",", ":")).encode()


def check(ok):
    if not ok:
        raise ValueError("invalid passive record")


def decode(wire, policy, g):
    if not wire:
        return [], [], []
    if policy == "compressed":
        wire = zlib.decompress(wire)
    data = json.loads(wire)
    check(type(data) is list and len(data) == 3)
    for rows, bounds in zip(data, [(g, 2, 6, 8, 2), (g, 2, 6, 8), (g, 2, 6, 8, 256)]):
        check(type(rows) is list)
        for row in rows:
            check(type(row) is list and len(row) == len(bounds))
            check(all(type(x) is int and 0 <= x < b for x, b in zip(row, bounds)))
    return data


def predict(d, h, x):
    if d == 0:
        return (h & x).bit_count() % 2
    if d == 1:
        return int((x - h) % 8 < 3)
    if d == 2:
        return int(x >= h)
    return (h >> ((x + x // 3) % 3)) & 1


def sensor(d, h, x):
    bits = f"{h:03b}"[::-1]
    if d == 0:
        return sum(int(b) for j, b in enumerate(bits) if x // 2**j % 2) % 2
    if d == 1:
        return int(x in [h, (h + 1) % 8, (h + 2) % 8])
    if d == 2:
        return int(h in range(x + 1))
    return int(bits[[0, 1, 2, 1, 2, 0, 2, 0][x]])


def infer(d, rows, claims, context):
    best = []
    alternatives = []
    for j in range(6):
        evidence = [(x, y) for _, c, i, x, y in rows if c == context and i == j]
        possible = [
            h for h in range(8) if all(predict(d, h, x) == y for x, y in evidence)
        ]
        check(possible)
        old = next(
            (h for _, c, i, h in reversed(claims) if c == context and i == j), None
        )
        best.append(old if old in possible else possible[0])
        alternatives.append(sum(1 << h for h in possible))
    return best, alternatives


def send(policy, rows, claims, versions, g, r, limit):
    if policy == "none" or policy == "loss" and g % 4 == 3:
        return b""
    if policy == "procedure":
        claims = [c for c in claims if c[0] == g]
    if policy in ("conclusion", "procedure", "provenance"):
        rows = []
    if policy not in (
        "rich",
        "archive",
        "provenance",
        "procedure",
        "conclusion",
        "persistent",
        "unlimited",
    ):
        claims = []
    if policy not in ("rich", "archive", "provenance", "persistent", "unlimited"):
        versions = []
    if policy == "dependency":
        kept = []
        known = set()
        for row in reversed(rows):
            key = tuple(row[1:4])
            if key not in known:
                kept.append(row)
                known.add(key)
        rows = kept[::-1]
    if policy == "random":
        r.shuffle(rows)
    if policy in ("rare", "frequency", "cost"):
        counts = Counter(tuple(row[1:4]) for row in rows)
        rows.sort(
            key=lambda a: {
                "rare": a[4],
                "frequency": counts[tuple(a[1:4])],
                "cost": 1 / len(encode(a)),
            }[policy]
        )
    if policy == "reservoir":
        # Two arrivals per generation. Fixed-size uniform sample.
        bank = rows[:-2]
        for j, row in enumerate(rows[-2:]):
            slot = r.randrange(2 * g + j + 1)
            if len(bank) < 28:
                bank.append(row)
            elif slot < 28:
                bank[slot] = row
        rows = bank
    while True:
        data = encode([rows, claims, versions])
        wire = zlib.compress(data) if policy == "compressed" else data
        if len(wire) <= limit:
            return wire
        if versions:
            versions = versions[6:]
        elif rows:
            rows = rows[:-1] if policy == "append" else rows[1:]
        elif claims:
            claims = claims[1:]
        else:
            return b""


def course(seed, d, scenario, length):
    r = Random(seed)
    worlds = [[r.randrange(8) for _ in range(6)] for _ in range(2)]
    order = r.sample(range(6), 6)
    for g in range(length):
        c = int(
            scenario == "shift" and g >= 8 or scenario == "return" and 4 <= g % 16 < 12
        )
        local = []
        for i in range(2):
            j = (
                order[(2 * g + i) % 6]
                if scenario in ("stable", "return", "shift")
                else r.randrange(6)
            )
            x = r.randrange(8)
            local.append([g, c, j, x, sensor(d, worlds[c][j], x)])
        yield c, local, worlds[c]


def persistent_fit(d, rows, c):
    # Direct elimination in one long-lived learner, no inherited ranking.
    sets = [set(range(8)) for _ in range(6)]
    for _, context, j, x, y in rows:
        if context == c:
            sets[j] = {h for h in sets[j] if predict(d, h, x) == y}
    return [min(a) for a in sets], [sum(1 << h for h in a) for a in sets]


def lineage(seed, d, scenario, policy, length=16, limit=LIMIT, trace=False):
    store = []
    wire = b""
    branch = b""
    rejected = rollback = lost = wrong = carried = real_peak = 0
    total = correct = eligible = harm = effort = peak = elapsed = 0
    history = []
    outputs = {}
    if policy in ("archive", "pooled", "unlimited"):
        limit = 10**7
    for g, (c, local, truth) in enumerate(course(seed, d, scenario, length)):
        start = perf_counter_ns()
        if policy == "branches" and g == length // 2:
            branch, wire = wire, b""
        rows, claims, versions = decode(wire, policy, g)
        if branch and g == length - 1:
            rows += decode(branch, policy, g)[0]
        continuous = policy in ("persistent", "memory", "unlimited", "pooled")
        if continuous:
            rows = list(store)
        if policy == "provenance":
            for _, context, j, h, mask in versions:
                if context == c and mask.bit_count() > 1:
                    claims = [a for a in claims if a[1:3] != [c, j] or a[0] > _]
        old, _ = infer(d, rows, claims, c)
        # A separate, untrusted correction is checked only against local evidence.
        if scenario == "dispute" and g:
            j = local[0][2]
            proposal = old[j] ^ (1 + g % 7)
            candidate = [g - 1, c, j, proposal]
            before = list(claims)
            claims = claims + [candidate]
            if any(k == j and predict(d, proposal, x) != y for _, _, k, x, y in local):
                claims = before
                rejected += 1
            elif g % 3 == 0:
                claims = before
                rollback += 1
            check(all(a in claims for a in before))
        inherited = rows.copy()
        if scenario == "active":
            for row in local:
                j = row[2]
                seen = {a[3] for a in rows if a[1:3] == [c, j]}
                row[3] = next(
                    (x for x in (1, 2, 4, 3, 5, 6, 0, 7) if x not in seen), row[3]
                )
                row[4] = sensor(d, truth[j], row[3])
        challenged = {
            j
            for _, _, j, x, y in local
            if predict(d, old[j], x) != y
            and any(a[1:3] == [c, j] for a in rows + claims)
        }
        rows += local
        best, alts = (
            persistent_fit(d, rows, c) if continuous else infer(d, rows, claims, c)
        )
        if policy == "procedure":
            # Closed lookup opcode, emitted only for fully determined modules.
            best = [
                old[j] if not any(a[2] == j for a in local) else h
                for j, h in enumerate(best)
            ]
        charge = (
            8 * (len(inherited) + len(rows))
            + 12 * len(claims)
            + len(versions)
            + len(wire)
            + 2
        )
        check(charge <= 65536)
        effort += charge
        # Count the data structures themselves, including nested integer objects once.
        if trace:
            import sys

            visited = set()

            def live(x):
                if id(x) in visited:
                    return 0
                visited.add(id(x))
                return sys.getsizeof(x) + (
                    sum(live(v) for v in x) if isinstance(x, list) else 0
                )

            real_peak = max(real_peak, live([rows, claims, versions, wire, best, alts]))
        claims = [a for a in claims if a[1] != c] + [
            [g, c, j, h]
            for j, h in enumerate(best)
            if policy != "procedure"
            or alts[j].bit_count() == 1
            or any(a[1:3] == [c, j] and a[3] == h for a in claims)
        ]
        versions += [[g, c, j, h, alts[j]] for j, h in enumerate(best)]
        peak = max(peak, len(encode([rows, claims, versions])))
        if continuous:
            store = rows[:]
            while len(encode([store, [], []])) > limit:
                store.pop(0)
        else:
            wire = send(policy, rows, claims, versions, g, Random(seed + g), limit)
        elapsed += perf_counter_ns() - start
        # Offline evaluator uses full independently constructed tables.
        verified = [
            all(predict(d, h, x) == sensor(d, truth[j], x) for x in range(8))
            for j, h in enumerate(best)
        ]
        wrong += sum(old[j] != truth[j] for j in range(6))
        carried += sum(old[j] != truth[j] and old[j] == best[j] for j in range(6))
        lost += sum(
            old[j] == truth[j] and best[j] != truth[j] and j not in challenged
            for j in range(6)
        )
        eligible += len(challenged)
        correct += sum(verified[j] for j in challenged)
        harm += sum(old[j] == truth[j] and not verified[j] for j in range(6))
        if trace:
            history.append(
                dict(
                    name=NAMES[g % 5],
                    context=c,
                    local=local,
                    old=old,
                    best=best,
                    alternatives=alts,
                    challenge=sorted(challenged),
                    verified=verified,
                    wire=len(wire),
                    work=effort,
                    received=inherited,
                    live=real_peak,
                )
            )
        if g + 1 in (1, 2, 4, 8, 16, 32, 64, 128):
            outputs[g + 1] = dict(
                service=int(all(verified)),
                fraction=sum(verified) / 6,
                bytes=total,
                peak=peak,
                work=effort,
                correct=correct,
                eligible=eligible,
                harm=harm,
                rejected=rejected,
                rollback=rollback,
                wrong=wrong,
                carried=carried,
                lost=lost,
                ns=elapsed,
                calls=2 * (g + 1),
            )
        if policy == "pooled":
            total += len(encode(local))
        elif not continuous:
            total += len(wire)
    return outputs, history


def blind(seed):
    r = Random(seed)
    target = set(r.sample(range(64), 8))
    offset = r.randrange(64)
    base = [(i + offset) % 64 for i in range(64)]
    out = {}
    for method in (
        "shared",
        "random",
        "complement",
        "diverse",
        "restricted",
        "different",
        "sensor",
    ):
        hits = set()
        errors = 0
        for g in range(4):
            bad = set(base[:16])
            if method == "random":
                bad = set(Random(seed + g).sample(range(64), 16))
            if method == "complement":
                bad = set(base[16 * g : 16 * g + 16])
            scores = [
                int((i in target) != (i in bad and method != "sensor"))
                for i in range(64)
            ]
            errors += sum(s != int(i in target) for i, s in enumerate(scores))
            available = [
                i
                for i in range(64)
                if method not in ("restricted", "different")
                or i % 2 == (g % 2 if method == "different" else 0)
            ]
            Random(seed + 100 + g).shuffle(available)
            if method != "diverse" or g % 2 == 0:
                available.sort(key=scores.__getitem__, reverse=True)
            hits.update(i for i in available[:4] if i in target)
        out[method] = len(hits) / 8
        out[method + ".missed"] = len(target - hits)
        out[method + ".errors"] = errors
    return out
