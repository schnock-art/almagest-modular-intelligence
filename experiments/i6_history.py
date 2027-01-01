# SPDX-License-Identifier: MPL-2.0
"""Read only. Reconstruct the draw stream separately from Night's adapters."""

import json
import random
from night_run import BASE, digest, pack, require


def history():
    root = BASE / "Comprehensive"
    key = json.loads((root / "opening").read_bytes())
    require(key == digest(pack(json.loads((root / "manifest").read_bytes()))))
    hashes = []
    for panel in ("primary", "confirmation"):
        totals = {}
        for i in range(96):
            h, r = json.loads((root / f"{panel}-{i:03}.block").read_bytes())
            require(h == digest(key.encode() + pack(r)))
            hashes.append(h)
            for c in r["cases"]:
                if c["p"] != 7:
                    continue
                rng = random.Random(r["seed"] * 100 + 12 * c["domain"] + 7)
                for _ in range(4):
                    rng.shuffle(list(range(32)))
                rows = []
                for _ in range(64):
                    bits = rng.randrange(32)
                    hit = rng.random() < c["rate"]
                    rows.append((1 if hit else bits >> 4, (bits >> 3) & 1, hit))
                encounter = any(x[2] for x in rows)
                conflict = any(
                    (1, b, False) in rows and (1, b, True) in rows for b in (0, 1)
                )
                a = c["assessment"]
                require(conflict == a["collision"])
                match = c["truth"] == c["predictions"]["directed"]
                require(match == bool(c["results"]["directed"][0]))
                group = totals.setdefault((c["rate"], encounter), [0] * 5)
                for j, value in enumerate(
                    [
                        1,
                        conflict,
                        2 in c["selected"],
                        sorted(c["selected"]) == [0, 2],
                        match and a["validation"] == 32,
                    ]
                ):
                    group[j] += value
        print(panel, sorted(totals.items()))
    require(
        digest(pack(hashes)) == json.loads((root / "complete").read_bytes())["blocks"]
    )


if __name__ == "__main__":
    history()
