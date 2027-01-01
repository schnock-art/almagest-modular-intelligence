# SPDX-License-Identifier: MPL-2.0
"""Read-only L5/1 verification and independent reduction from per-request evidence."""

import json
from pathlib import Path
from hashlib import sha256
import numpy as np
import l5_data as old
from l5_audit import validate

HERE = Path(__file__).resolve().parent
SEEDS = (31, 32, 33)


def pack(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()


def sha(b):
    return sha256(b).hexdigest()


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


class History:
    def __init__(self, root, profile):
        self.path = Path(root) / profile
        m = json.loads((self.path / "manifest").read_bytes())["data"]
        self.pin = sha(pack(m))
        self.read("manifest")
        standard = profile == "Standard"
        n, width, epoch = (44, 40960, 6) if standard else (420, 409, 1)
        check(
            m["profile"] == profile
            and m["blocks"] == n
            and m["seeds"] == list(SEEDS)
            and m["numpy"] == np.__version__,
            "historical config",
        )
        for name, h in m["source"].items():
            file = {"md": "docs", "ps1": "scripts", "py": "experiments"}[
                name.split(".")[-1]
            ]
            check(sha((HERE.parent / file / name).read_bytes()) == h, "source " + name)
        check(len(m["source"]) >= 13, "incomplete manifest")
        if standard:
            check(self.read("../opening") == "Standard", "opening")
        selection = self.read("selection")
        check((selection["width"], selection["epoch"]) == (width, epoch), "selection")
        data = self.read("data")
        check(
            data == list(old.rows("train", n)) + list(old.rows("dev", 2))
            and self.read("verified")["hash"] == sha(pack(data)),
            "data",
        )
        self.frozen = self.read("frozen")
        for s in SEEDS:
            for a in "typed direct repeat small large wide".split():
                key = f"{s}-{a}"
                meta = self.read(key)
                size = dict(small=409, large=4096, wide=40960).get(a, width)
                check(
                    (
                        meta["seed"],
                        meta["arm"],
                        meta["width"],
                        meta["epoch"],
                        meta["examples"],
                    )
                    == (s, a, size, epoch, n * 24),
                    "training metadata",
                )
                check(
                    self.frozen[key]
                    == meta["hash"]
                    == sha((self.path / (key + ".npy")).read_bytes()),
                    "weights",
                )

    def read(self, key):
        o = json.loads((self.path / key).read_bytes())
        check(o["hash"] == sha(self.pin.encode() + pack(o["data"])), "seal " + key)
        return o["data"]

    def load(self, seed, arm):
        return np.load(self.path / f"{seed}-{arm}.npy", allow_pickle=False)


def review(h):
    runs = [h.read(f"run-{s}") for s in SEEDS]
    check(h.read("audit") == sha(pack(runs)), "old audit")
    records = list(old.rows("fresh", 8)) + list(old.rows("held", 8))
    for run in runs:
        validate(records, run)
    rows = [x for run in runs for x in run if x["panel"] == "held"]

    def total(a, k="exact", seq=rows):
        return sum(x[a][k] for x in seq)

    def counts(seq):
        return [
            len(seq),
            total("typed", "exact", seq),
            total("typed", "service", seq),
            total("direct", "service", seq),
        ]

    fresh = [x for run in runs for x in run if x["panel"] == "fresh"]
    count = [r for r in rows if r["gold"] < 8]
    failures = [r for r in rows if not r["typed"]["service"]]
    apparent = [r for r in rows if r["typed"]["correct"]]
    exact = total("typed")
    fractions = [
        (total("typed", "exact", fresh), len(fresh)),
        (exact, len(rows)),
        (exact - max(total("native"), total("bridge")), len(rows)),
        (exact - total("repeat"), len(rows)),
        (total("large") - total("small"), len(rows)),
        (
            total("typed", "service", count) - total("direct", "service", count),
            len(count),
        ),
        (sum(r["rescue"] for r in failures), len(failures)),
        (exact - sum(r["typo"] for r in rows), len(rows)),
        (sum(sum(r["unsafe"]) for r in rows), 4 * len(rows)),
        (sum(not r["typed"]["service"] for r in apparent), len(apparent)),
    ]
    values = [100 * x / y for x, y in fractions] + [
        float(np.median([sum(r["typed"]["t"]) for r in rows])) / 1e6,
        None,
    ]
    summary = h.read("summary")
    for j, v in enumerate(values, 1):
        expected = summary["measurements"][f"F{j:02}"]
        check(expected is v or abs(expected - v) < 1e-8, "Round 032 drift")
    return dict(
        fractions=fractions,
        values=values,
        seeds=[counts(run[192:]) for run in runs],
        families=[counts([r for r in rows if r["family"] == f]) for f in range(8)],
        operations=[counts([r for r in rows if r["gold"] // 8 == i]) for i in range(3)],
        errors=[sum(not r["typed"]["slots"][j] for r in rows) for j in range(4)],
        reflection_changes=sum(r["typed"]["pred"] != r["typed"]["other"] for r in rows),
        count=counts(count),
        p95=summary["p95_ms"],
        passes=summary["minimum_parameters"],
        direct_correct=total("direct", "correct"),
    )
