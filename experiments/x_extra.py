# SPDX-License-Identifier: MPL-2.0
"""Exploratory controls on the exposed stable panel."""

import json, tracemalloc
from random import Random
from x_trial import block, channel, referee, run
from x_plan import solve
from a43_cost import Package, measure


def dispatch(c):
    v = c.view
    route = ("study", "apply") if v.unit == "bits" else ("scale", "interval", "flag")
    route += ("report" if v.goal == "report" else "bloom",)
    return referee(c, solve(v, channel(c, "typed"), route)[0])


def study():
    try:
        p = Package()
    except (AttributeError, OSError):
        p = None
    jobs = [list(block(i, "stable")) for i in range(8)]
    output = {}
    for k in range(3):
        for name in ("dispatch", "typed", "authored"):

            def service(c):
                return dispatch(c) if name == "dispatch" else run(c, name)[0]["success"]

            c = jobs[0][k]
            service(c)
            tracemalloc.start()
            service(c)
            peak = tracemalloc.get_traced_memory()[1]
            live = sum(
                x.count for x in tracemalloc.take_snapshot().statistics("filename")
            )
            tracemalloc.stop()
            count = 4000 if k == 0 else 3
            ok, cost = measure(
                p, lambda: sum(service(j[k]) for j in jobs for _ in range(count))
            )
            output[c.kind + "-" + name] = [8 * count, ok, peak, live, *cost]
    # Alternating identities and repeats. Only observations, delivered code or route survive.
    for shuffled in (False, True):
        seq = (
            list(range(8)) * 2 if shuffled else [i for i in range(8) for _ in range(2)]
        )
        if shuffled:
            Random(634).shuffle(seq)
        for policy in (
            "fresh",
            "episode",
            "procedure",
            "selective",
            "irrelevant",
            "education",
        ):
            bank = {}

            def lifetime():
                good = asks = rejected = 0
                for i in seq:
                    c = jobs[i][-1]
                    # The classroom channel and its version are public here.
                    key = c.checks
                    mem = {}
                    if policy == "episode" and key in bank:
                        from sk_trial import reconstruct

                        mem["code"] = reconstruct(bank[key])
                    if (
                        policy in ("procedure", "selective", "education")
                        and key in bank
                    ):
                        mem["code"] = bank[key]
                    if policy == "irrelevant":
                        mem["code"] = jobs[(i + 1) % 8][-1].lesson[1]
                    log, _ = run(c, "typed" if policy == "education" else "local", mem)
                    if policy == "selective":
                        bank.clear()
                    if policy == "episode" and log.get("pairs"):
                        bank[key] = log["pairs"]
                    elif (
                        policy in ("procedure", "selective", "education")
                        and "code" in mem
                    ):
                        bank[key] = mem["code"]
                    good += log["success"]
                    asks += log["questions"]
                    rejected += sum(not entry[2] for entry in log["lessons"])
                return [good, asks, rejected, len(bank), len(repr(bank))]

            stats, cost = measure(p, lifetime)
            output[policy + str(shuffled)] = stats + cost
    return output


if __name__ == "__main__":
    print(json.dumps(study(), indent=2))
