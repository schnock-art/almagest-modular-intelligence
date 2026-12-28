"""Separate history and acquisition-cost populations."""

from b31_trial import (
    Agent,
    trajectory,
    play,
    stream,
    key,
    path,
    read,
    save,
    measure,
    guard,
    exclusive,
    DOMAINS,
)
from b31_world import score, flower, visual_check, patch
from i_study import send
from m314_store import digest


def development(dom, seed, cal):
    rows = trajectory(dom, "abrupt", seed, 512)
    # Identical 128 transition opportunities, final exposure and objectives.
    histories = {}
    for name, p in [
        ("stable", 0.001),
        ("volatile", 0.35),
        ("mixed", 0.07),
        ("irrelevant", 0.5),
    ]:
        r = stream(seed + 900, name)
        histories[name] = (sum(r.random() < p for _ in range(128)), 128)
    histories.update(
        empty=(1, 40), restore=histories["stable"], transplant=histories["volatile"]
    )
    result = {}
    for name, h in histories.items():
        result[name] = {}
        for forced in [False, True]:
            x = play(dom, rows, "adaptive", seed + 100000, cal, h, forced, True)
            log = x.pop("trace")
            x["intended"] = sum(a["requested"] for a in log)
            x["late"] = sum(a["requested"] for a in log[-128:])
            x["observed"] = digest(str([a["evidence"] for a in log]).encode())
            x["history"] = h
            result[name]["forced" if forced else "free"] = x
    return result


def physical(dom, rows, name, cal):
    agent = Agent(dom, name, len(rows), 780000)
    ok = probes = 0
    receipts = []
    for i, t in enumerate(rows):
        if agent.request(i, t["task"][0]):
            probes += 1
            if dom == "art":
                # Uncached patch render per available replicate, with original corruptions.
                for _ in t["ref"]:
                    patch(int(t["h"]))
            agent.update(i, t["ref"])
        agent.confidence(i, cal)
        if dom == "art":
            b = flower(agent.action)
            if i % 16 == 0:
                file, b = send(dict(domain=dom, tick=i), b)
                receipts.append([file, digest(b), agent.action, t["end"]])
            good = visual_check(b, int(t["end"]))
            if good != score(dom, t, agent.action):
                raise ValueError("renderer lookup")
        else:
            good = score(dom, t, agent.action)
        ok += good
    return dict(ok=ok, probes=probes, receipts=receipts)


def run(n):
    from e42_local import Meter

    guard()
    m = Meter()
    token = key()
    try:
        cal = read(path(n, "cal"), token)
        for j in range(16):
            p = path(n, "extra" + str(j))
            with exclusive(p.with_suffix(".lock")):
                if p.exists():
                    read(p, token)
                    continue
                dev = {
                    d: development(d, 560000 + 100 * j + k, cal[d]["data"])
                    for k, d in enumerate(DOMAINS)
                }
                econ = {}
                if j < 4:
                    rows = trajectory("art", "volatile", 580000 + j, 64)
                    for a in stream(581000 + j, "order").sample(
                        ["never", "always", "floor", "adaptive", "period5"], 5
                    ):
                        econ[a] = measure(
                            m, physical, "art", rows, a, cal["art"]["data"]
                        )
                save(p, token, dict(development=dev, economy=econ))
    finally:
        m.close()
    print("supplements complete")
