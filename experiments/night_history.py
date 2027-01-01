# SPDX-License-Identifier: MPL-2.0
from lg4 import require, pack, RULES, identify
from lg4_run import digest
import json


def historical(base):
    root = base / "Overnight"
    key = digest((root / "manifest").read_bytes())
    require(json.loads((root / "opening").read_bytes()) == key)
    hashes = []
    for i in range(2048):
        h, r = json.loads((root / f"{i:05}.block").read_bytes())
        require(
            h == digest(key.encode() + pack(r))
            and r["risks"] == [1, 0]
            and r["seed"] == 3600000 + i
        )
        hashes.append(h)
    require(
        digest(pack(hashes)) == json.loads((root / "complete").read_bytes())["blocks"]
    )
    target = (0, 4, 9)
    pool, trace = identify(target, "fixed", None)
    for i in range(13):
        remaining = [
            h
            for h in RULES
            if set(h).intersection(range(i)) == set(target).intersection(range(i))
        ]
        if len(remaining) == 1:
            require(len(trace) == i and pool == remaining)
            break
    require(not any(set(h) == set(target) for h in RULES))
    print(
        "2048 pairs, surviving rules",
        len(RULES),
        pool,
        "first excluded differences",
        sorted(set(pool[0]) ^ set(target)),
    )
    path = base / "public/diagnostic-1432669146163400.json"
    if path.exists():
        data = json.loads(path.read_bytes())
        for name, (_, h) in data["inputs"].items():
            require((path.parent / name).resolve().parent == path.parent.resolve())
            require(digest((path.parent / name).read_bytes()) == h)
        print(
            "retired Wordnet path controls",
            data["wordnet"]["closure"],
            data["wordnet"]["masked_parents"],
        )
