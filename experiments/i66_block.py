# SPDX-License-Identifier: MPL-2.0
from random import Random
from itertools import combinations
from i6_plan import job
from i6_audit import cause, audit, require, value
from i66_search import search, RANK, SINGLE
from i66_life import lineage, blind, POLICIES, predict, sensor


def follow(j, steps, group, witnesses):
    """Repair the first hit using single-coordinate or grouped interventions."""
    read = cause(j)
    hit = next(
        (i for i, s in enumerate(steps) if s["reported"] != s["predicted"]), None
    )
    if hit is None:
        return 0, 0
    x = steps[hit]["x"]
    candidates = [c for k in (1, 2, 3) for c in combinations(range(3, len(x)), k)]
    for s in steps[:hit]:
        candidates = [c for c in candidates if any(s["x"][i] != x[i] for i in c)]
    rng = Random(j["seed"])
    for t in range(63 - hit):
        if len(candidates) == 1:
            break
        if group:
            choices = [
                set(rng.sample(range(3, len(x)), max(1, (len(x) - 3) // 4)))
                for _ in range(8)
            ]
            change = min(
                choices,
                key=lambda a: abs(
                    2 * sum(a.isdisjoint(c) for c in candidates) - len(candidates)
                ),
            )
        else:
            change = {3 + t % (len(x) - 3)}
        y = [(v + 1) % 10 if i in change else v for i, v in enumerate(x)]
        observed = read(y)
        candidates = [c for c in candidates if change.isdisjoint(c) == observed]
    require(bool(candidates))
    frozen = candidates[0]
    verified = all(
        value(j["d"], w["x"], all(w["x"][i] == x[i] for i in frozen))
        == w["independent"]
        for w in witnesses
    )
    # Verify necessity independently for every selected coordinate.
    return int(verified), int(
        all(
            (not read(x[:i] + [(x[i] + 1) % 10] + x[i + 1 :])) == (i in candidates[0])
            for i in range(3, len(x))
        )
    )


def block(seed, worker, wide=True, extended=False):
    jobs = [
        job(seed + 100 * d, d, 3, [8, 12, 19, 25][(seed + d) % 4], "ami", trace=True)
        for d in range(4)
    ]
    result = []
    for d, (j, row) in enumerate(zip(jobs, worker.run(jobs))):
        audit(j, row)
        s = seed + 100 * d
        out = search(s, d, wide)
        out["p3.original"] = int(row["recovered"])
        out["p3.single"], out["p3.single.exact"] = follow(
            j, row["steps"], False, row["witnesses"]
        )
        out["p3.group"], out["p3.group.exact"] = follow(
            j, row["steps"], True, row["witnesses"]
        )
        out["p3.hit"] = int(bool(row["encounter"]))
        out.update({"blind." + k: v for k, v in blind(s).items()})
        for h in range(8):
            for x in range(8):
                require(sensor(d, h, x) == predict(d, h, x))
        for scene in ("stable", "return", "shift", "overlap", "active", "dispute"):
            policies = (
                POLICIES
                if scene == "stable"
                else ["none", "conclusion", "rich", "dependency", "archive"]
            )
            for p in policies:
                length = (
                    (128 if extended else 64)
                    if scene == "stable"
                    and p
                    in (
                        "rich",
                        "dependency",
                        "archive",
                        "none",
                        "persistent",
                        "conclusion",
                    )
                    else 16
                )
                records, _ = lineage(s, d, scene, p, length)
                for g, stats in records.items():
                    if g != 16 and scene != "stable":
                        continue
                    for key, v in stats.items():
                        if g == 16 or key in ("service", "bytes", "fraction"):
                            out[f"{scene}.{g}.{p}.{key}"] = v
        for policy in POLICIES:
            for limit in (256, 100000):
                record = lineage(s, d, "overlap", policy, 16, limit)[0][16]
                for metric in ("bytes", "service", "fraction", "work", "peak"):
                    out[f"stress.{limit}.{policy}.{metric}"] = record[metric]
        result.append(out)
    return result


def select(rows):
    def winner(names, template):
        return max(names, key=lambda m: sum(a[template.format(m)] for a in rows))

    return [
        winner(RANK[1:], "rank.{}"),
        winner(SINGLE, "mixed.{}.ok"),
        winner(["single", "group"], "p3.{}"),
        winner(SINGLE[:-1], "mixed.{}.ok"),
    ]


if __name__ == "__main__":
    from i6_plan import Worker
    from time import perf_counter
    import json

    start = perf_counter()
    with Worker() as w:
        rows = [a for i in range(8) for a in block(9000 + 1000 * i, w, False)]
    print(select(rows), perf_counter() - start, len(json.dumps(rows)) // 8)
    for key in rows[0]:
        if (
            key.startswith(("rank.", "p3."))
            or key.endswith(".ok")
            and not key.startswith("limited")
            or key.startswith(("stable.16.", "return.16."))
            and key.endswith("service")
        ):
            print(key, sum(a[key] for a in rows))
