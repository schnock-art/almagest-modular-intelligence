"""Exploratory. Can a single current reference safely index earlier calibrations?"""

import json
from env_trial import (
    DOMAINS,
    guard,
    repeat,
    measure,
    read,
    save,
    path,
    pin,
    exclusive,
    decide,
)
from env_lab import task, probe, execute
from env_review import cost
from m314_store import encode
from e42_local import Meter


def bank(domain, seed, prior, cue):
    out = []
    store = {}
    for i, h in enumerate(
        [(0, 0)] * 4 + [(6, 1)] * 4 + [(0, 0)] * 3 + [(6, 0), (12, 0), (0, 0), (0, 0)]
    ):
        t = task(domain, "absolute", seed + i)
        k = probe(t, h, cue)
        hit = k in store
        if not hit:
            other = "zero" if cue == "span" else "span"
            store[k] = {cue: k, other: probe(t, h, other)}
        d = decide(t, h, prior, "passive", 0, store[k])
        r = execute(t, d["action"], (0, 1) if i == 14 else h, False)
        out.append(dict(hit=hit, ok=r["ok"], bytes=len(encode(store))))
    return out


def run():
    guard()
    token = pin()
    prior = read(path(1, "history"), token)["data"]["prior"]
    meter = Meter()
    stats = {}
    try:
        for domain in DOMAINS:
            for cue in ("zero", "span"):
                groups = []
                for j in range(32):
                    dest = path("bank-" + domain + "-" + cue, j)
                    with exclusive(dest.with_suffix(".lock")):
                        if not dest.exists():
                            save(
                                dest,
                                token,
                                measure(
                                    meter,
                                    repeat,
                                    bank,
                                    domain,
                                    430020 + 100 * j,
                                    prior,
                                    cue,
                                ),
                            )
                        groups.append(read(dest, token))
                rows = [r for g in groups for r in g["data"]]
                stats[domain + "-" + cue] = dict(
                    cost(groups, 20 if domain == "measure" else 1),
                    ok=sum(r["ok"] for r in rows),
                    probes=sum(2 - int(r["hit"]) for r in rows),
                    max_bytes=max(r["bytes"] for r in rows),
                    return_ok=sum(r["ok"] for g in groups for r in g["data"][8:11]),
                    failed_hits=sum(r["hit"] and not r["ok"] for r in rows),
                )
    finally:
        meter.close()
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    run()
