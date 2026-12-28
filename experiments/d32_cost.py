"""Supplemental operational windows, outside the paired inference."""

import sys, json
from e42_local import Meter
import d32_trial as t


def costs(n):
    key = t.pin()
    cal = t.read(t.path(n, "cal"), key)
    jobs = []
    for b in range(48):
        data = t.read(t.path(n, b), key)["data"]
        for j, d in enumerate(t.DOMS):
            seed = 800000 + b * 1000 + 400 * j
            jobs.append((d, seed, t.trajectory(d, "abrupt", seed, 512), data[d]))

    def control(k):
        total = accepted = 0
        for d, seed, rows, v in jobs:
            a = t.Agent(d, "adaptive", 512, seed + 100, v[k]["history"])
            for i, r in enumerate(rows):
                if a.request(i, r["task"][0]):
                    accepted += 1
                    a.update(i, r["ref"])
                a.confidence(i, cal[d])
                total += int(t.score(d, r, a.action))
            assert v[k]["free"]["state"] == [a.events, a.exposure, a.action, a.last]
        return total, accepted

    def batch(k):
        for _ in range(5):
            x = control(k)
        return x

    record = jobs[0][-1]["W"]["record"]
    local = jobs[0][-1]["A"]["record"]
    a = t.Agent("art", "adaptive", 0, 0)

    def small(name):
        for i in range(20000):
            if name == "school":
                t.educate(i % 48, "A")
            elif name == "snapshot":
                t.snapshot(a, "local")
            elif name == "validate":
                assert t.digest(t.encode(record[0])) == record[1]
            elif name == "transfer":
                t.install(a, record)
            elif name == "restore":
                t.install(a, local)
            elif name == "request":
                a.request(512, "warm")
            elif name == "maintenance":
                a.update(i, [(i % 4)] * 3)

    control("A")
    control("W")
    m = Meter()
    try:
        out = {}
        for k in "AWWA":
            out.setdefault(k, []).append(t.measure(m, batch, k))
        for name in [
            "school",
            "snapshot",
            "validate",
            "transfer",
            "restore",
            "request",
            "maintenance",
        ]:
            out[name] = t.measure(m, small, name)["meter"]
        return out
    finally:
        m.close()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("enable assertions")
    print(json.dumps(costs(int(sys.argv[1])), indent=2))
