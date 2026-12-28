"""Post-hoc dependency lookup on consulted tasks, with protected final checks."""

import json
from env_trial import (
    path,
    read,
    pin,
    measure,
    save,
    exclusive,
    repeat,
    DOMAINS,
    cases,
    guard,
)
from env_lab import probe, execute
from env_review import cost
from e42_local import Meter
from o1_art import RED, BLUE


def direct(domain, seed):
    records = []
    for t, label, h, end in cases(domain, seed):
        relative = t["kind"] == "relative"
        x = t.get("declared", {}).get("zero")
        if relative:
            x = 0
        if x is None:
            x = probe(t, h, "zero")
        gain = probe(t, h, "span")
        a = None
        if gain in (0, 1):
            if domain == "art":
                a = (-x, BLUE if gain else RED)
            else:
                u, v = t["raw"]
                a = ((v - u) if relative else (u - x)) / (1 + gain)
        records.append(execute(t, a, end, False))
    return records


def run():
    guard()
    token = pin()
    m = Meter()
    try:
        for domain in DOMAINS:
            groups = []
            for j in range(32):
                row = read(path(1, j), token)
                dest = path("lookup-" + domain, j)
                with exclusive(dest.with_suffix(".lock")):
                    if not dest.exists():
                        save(
                            dest, token, measure(m, repeat, direct, domain, row["seed"])
                        )
                    x = read(dest, token)
                    if x["data"] != [
                        r["result"] for r in row[domain]["arms"]["active"]["data"]
                    ]:
                        raise ValueError("different delivery")
                    groups.append(x)
            print(domain, json.dumps(cost(groups, 20 if domain == "measure" else 1)))
    finally:
        m.close()


if __name__ == "__main__":
    run()
