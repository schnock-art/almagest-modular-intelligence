# SPDX-License-Identifier: MPL-2.0
"""Read-only second implementation of the 16-lifetime inheritance endpoints."""

import json
import sys
import os
import zlib
from hashlib import sha256
from pathlib import Path
from i66_life import course, sensor


def check(ok):
    if not ok:
        raise ValueError("inheritance accounting mismatch")


def size(obj):
    return len(json.dumps(obj, separators=(",", ":")).encode())


def audit(seed, d, scene, arm):
    # Maintain admissible integer sets directly from retained observations.
    evidence = []
    labels = {}
    revisions = []
    eligible = correct = cost = 0
    for g, (context, local, truth) in enumerate(course(seed, d, scene, 16)):

        def options(index):
            result = set(range(8))
            for _, c, j, x, y in evidence:
                if c == context and j == index:
                    result.difference_update(
                        [v for v in result if sensor(d, v, x) != y]
                    )
            return result

        def select(index):
            allowed = options(index)
            prior = labels.get((context, index), (None, None))[1]
            return prior if prior in allowed else min(allowed)

        challenges = {
            j
            for _, c, j, x, y in local
            if (c, j) in labels and sensor(d, select(j), x) != y
        }
        evidence.extend(local)
        decisions = [select(j) for j in range(6)]
        eligible += len(challenges)
        correct += sum(decisions[j] == truth[j] for j in challenges)
        if g == 15:
            return int(decisions == truth), cost, eligible, correct
        if arm == "none":
            evidence.clear()
            continue
        if arm == "persistent":
            while size([evidence, [], []]) > 1024:
                evidence.pop(0)
            continue
        if arm == "dependency":
            unique = {}
            for record in evidence:
                unique[tuple(record[1:4])] = record
            evidence = list(unique.values())
            cost += size([evidence, [], []])
            continue
        for j, h in enumerate(decisions):
            labels[context, j] = (g, h)
            if arm != "conclusion":
                revisions.append([g, context, j, h, sum(2**v for v in options(j))])
        if arm == "conclusion":
            evidence.clear()
        claims = [[t, c, j, h] for (c, j), (t, h) in labels.items()]
        if arm == "rich":
            while size([evidence, claims, revisions]) > 1024:
                if revisions:
                    del revisions[:6]
                else:
                    evidence.pop(0)
        cost += size([evidence, claims, revisions])


def verify(folder):
    seal = json.loads((folder / "complete.json").read_bytes())
    manifest = (folder / "registration.json").read_bytes()
    check(sha256(manifest).hexdigest() == seal["registration"])
    config, panels = json.loads(manifest)
    check(config["profile"] == folder.name)
    hashes = []
    order = ["engineering"] if folder.name == "Smoke" else ["primary", "confirmation"]
    check(set(panels) == set(order))
    for panel in order:
        seeds = panels[panel]
        for i, seed in enumerate(seeds):
            raw = (folder / f"{panel}-{i:04}.block").read_bytes()
            hashes.append(sha256(raw).hexdigest())
            _, rows = json.loads(zlib.decompress(raw))
            check(len(rows) == 4)
            for d, row in enumerate(rows):
                for scene, arms in (
                    ("stable", "none rich persistent dependency archive"),
                    ("return", "rich conclusion"),
                ):
                    for arm in arms.split():
                        service, cost, eligible, correct = audit(
                            seed + d * 100, d, scene, arm
                        )
                        key = f"{scene}.16.{arm}."
                        check(
                            service == row[key + "service"]
                            and cost == row[key + "bytes"]
                        )
                        if arm == "rich":
                            check(
                                eligible == row[key + "eligible"]
                                and correct == row[key + "correct"]
                            )
        print(panel, len(seeds), "blocks checked")
    check(
        sha256(json.dumps(hashes, separators=(",", ":")).encode()).hexdigest()
        == seal["blocks"]
    )
    print("Independent service, transmission and correction checks passed")


if __name__ == "__main__":
    profile = sys.argv[1]
    check(profile in ("Smoke", "Standard", "Comprehensive", "Extended"))
    verify(Path(os.environ["LOCALAPPDATA"]) / "Almagest" / "I66-1" / profile)
