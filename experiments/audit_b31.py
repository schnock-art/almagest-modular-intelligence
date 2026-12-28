"""Separate trajectory replay, independent success checks and dependence sensitivity."""

import sys, json, math
from collections import Counter
from m314_store import digest, encode, read
from o1_ports import HOME
from b31_trial import path, key, DOMAINS, REGIMES, N, play
from b31_world import trajectory, flower, display, visual_check
from b31_policy import RATES


def independent(dom, t, a):
    if dom == "art":
        return a == t["end"]
    k, left, right = t["task"]
    x, y = t["truth"]
    if k == "relative":
        return abs(right - left - (1 + 0.12 * a) * (y - x)) <= 1.5 * (1 + 0.12 * a)
    if k == "absolute":
        return abs(left - 4 * a - (1 + 0.12 * a) * x) <= 2 * (1 + 0.12 * a)
    return (left >= 42 * (1 + 0.12 * a) + 4 * a) == (x >= 42)


def audit(n):
    token = key()
    cal = read(path(n, "cal"), token)
    out = {d: Counter() for d in DOMAINS}
    files = set()
    for j in range(16):
        b = read(path(n, j), token)
        e = read(path(n, "extra" + str(j)), token)
        for v in e["economy"].values():
            for name, sha, a, m in v["data"]["receipts"]:
                p = HOME / name
                assert p.resolve().parent == HOME and name not in files
                files.add(name)
                raw = p.read_bytes()
                assert digest(raw) == sha and raw == flower(a)
                rgb = display(raw, int(m))
                assert visual_check(raw, int(m)) == (a == m)
                assert bool((rgb[:, :, 0].astype(float) - rgb[:, :, 2] > 85).any()) == (
                    a % 2 == m % 2
                )
        for d in DOMAINS:
            dev = e["development"][d]
            for pair in dev.values():
                for trial in pair.values():
                    for timer in ("decision_ns", "update_ns"):
                        assert trial.pop(timer) >= 0
            assert (
                dev["stable"] == dev["restore"] and dev["volatile"] == dev["transplant"]
            )
            assert len({a["forced"]["observed"] for a in dev.values()}) == 1
            assert len({a["forced"]["actions"] for a in dev.values()}) == 1
            stats = out[d]
            for z, reg in enumerate(REGIMES):
                cell = b["block"][d]["cells"][reg]
                seed = cell["seed"]
                rows = trajectory(d, reg, seed, N)
                assert digest(encode(rows)) == cell["environment"]
                policies = cell["policies"]
                for rate in RATES:
                    assert (
                        policies["period" + str(rate)]["probes"]
                        == policies["random" + str(rate)]["probes"]
                        == round(rate * N / 100)
                    )
                for name in ("adaptive", "floor", "confidence", "random5", "period5"):
                    r = play(d, rows, name, seed + 100000, cal[d]["data"], trace=True)
                    log = r.pop("trace")
                    assert all(
                        r[k] == v
                        for k, v in policies[name].items()
                        if k not in ("trace", "decision_ns", "update_ns")
                    )
                    assert all(
                        independent(d, t, l["action"]) == l["verified"]
                        for l, t in zip(log, rows)
                    )
                    if reg == "abrupt":
                        j0 = next(i for i, r in enumerate(rows) if r["h"])
                        stats[name + "_censored"] += int(
                            policies[name]["delay"] == N - j0
                        )
                    if reg == "biased" and name == "adaptive":
                        for l, t in zip(log, rows):
                            refs = t["ref"]
                            if not l["probe"] or len(refs) != 3:
                                continue
                            if d == "art":
                                agree = len(set(refs)) == 1
                            else:
                                agree = (
                                    max(r[0] for r in refs) - min(r[0] for r in refs)
                                    <= 3
                                )
                            if agree:
                                q = l["confidence"]
                                inflated = q**3 / (q**3 + (1 - q) ** 3)
                                stats["agree"] += 1
                                stats["ok"] += int(l["verified"])
                                for label, p in [("cluster", q), ("tripled", inflated)]:
                                    stats[label] += p
                                    stats[label + "_loss"] -= math.log(
                                        p if l["verified"] else 1 - p
                                    )
                assert digest(encode(rows)) == cell["environment"]
    assert len(files) == 80
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    audit(int(sys.argv[1]))
