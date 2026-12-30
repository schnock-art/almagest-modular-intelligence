# SPDX-License-Identifier: MPL-2.0
"""Conservative authored admission. Closed grammar is independent of model solvers."""

import re, json, random, time
from collections import Counter
from b2_model import intention
from b2_generate import Queue, generate, design
from b2_score import solve
from b2_store import Store, pack


def normal(t):
    return " ".join(t.lower().split()).strip(" .?!")


def classify(t):
    if not t:
        return None
    ops = [
        bool(re.search(p, t.lower()))
        for p in (
            r"\b(add|adding|added|addition|plus|sum|total)\b|\+",
            r"\b(times|product|multiply|multiplying|multiplied|multiplication)\b|[*x]",
        )
    ]
    return ["add", "multiply"][ops.index(True)] if sum(ops) == 1 else None


def accept(i, t):
    if not t:
        return False
    op, x, y = intention(i)
    s = normal(t)
    if sorted(re.findall(r"\d+", s)) != sorted(map(str, [x, y])):
        return False
    if not re.fullmatch(r"[a-z0-9 ,+*]+", s):
        return False
    n = re.sub(r"\d+", "N", s).replace(",", "")
    prefix = r"(?:(?:please |can you |could you |what is |what are |how much is |find |calculate |compute |give me |the |what do you get (?:when|if) you )*)"
    core = (
        r"(?:sum of N and N|add N (?:and|to) N|adding N (?:and|to) N|N (?:plus|added to) N|N *\+ *N)"
        if op == "add"
        else r"(?:product of N and N|multiply N (?:and|by) N|multiplying N (?:and|by) N|N (?:times|multiplied by) N|N *[x*] *N)"
    )
    return bool(re.fullmatch(prefix + core + r"(?: together| please)?", n))


def data(s):
    out = []
    for m in ("small", "large"):
        with Queue(s, m, offline=True) as q:
            for i, k, style in design():
                rid, r, words, ids = generate(q, i, k, style)
                for j, (t, wid) in enumerate(zip(words, ids)):
                    start = time.perf_counter_ns()
                    ok = accept(i, t)
                    dt = time.perf_counter_ns() - start
                    d = s.read(wid)
                    size = len(
                        pack(
                            dict(
                                id=wid,
                                scope=s.scope,
                                kind="word",
                                policy=s.policy,
                                body=d,
                                checksum="0" * 64,
                            )
                        )
                    )
                    out.append(
                        dict(
                            m=m,
                            i=i,
                            k=k,
                            j=j,
                            t=t,
                            style=style,
                            id=wid,
                            ok=ok,
                            ns=dt,
                            size=size,
                            r=r,
                        )
                    )
    return out


def paired(rows):
    bank = {}
    for r in rows:
        if r["ok"] and r["i"] < 1100:
            bank.setdefault(r["i"], {}).setdefault(r["m"], r)
    return [v for i, v in sorted(bank.items()) if len(v) == 2][:40]


def cross(s, rows, offline):
    pairs = paired(rows)
    results = []
    for solver in ("small", "large"):
        with Queue(s, solver, 100, 300, offline) as q:
            for pair in pairs:
                for m, r in pair.items():
                    op, x, y = intention(r["i"])
                    from b2_words import literal

                    assert sorted(
                        map(int, re.findall(r"\d+", literal(r["i"], r["t"])))
                    ) == [x, y]
                    ref = "A" if op == "add" else "B"
                    _, v = solve(q, dict(text=r["t"]), ref, draw=m, offline=offline)
                    results.append(
                        dict(
                            solver=solver,
                            author=m,
                            i=r["i"],
                            rule=classify(r["t"]) == op,
                            **v,
                        )
                    )
    return results


def spots(rows):
    rng = random.Random(552)
    sample = []
    for ok in [True, False]:
        choices = [r for r in rows if r["t"] and r["ok"] == ok and r["i"] < 1100]
        sample += rng.sample(choices, 16)
    rng.shuffle(sample)
    return sample


if __name__ == "__main__":
    s = Store(scope="calibration")
    rows = data(s)
    print(Counter((r["m"], r["ok"]) for r in rows), len(paired(rows)))
    for j, r in enumerate(spots(rows)):
        print(j, *intention(r["i"]), json.dumps(r["t"])[:128])
    print(len(cross(s, rows, False)))
    s.close()
