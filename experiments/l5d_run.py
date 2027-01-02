# SPDX-License-Identifier: MPL-2.0
from hashlib import sha256
import json
import msvcrt
import os
from pathlib import Path
import platform
import shutil
import sys
from statistics import mean
from time import perf_counter

import numpy as np

from lg4 import pack, require
from l5d_gallery import gallery
from l5d_panel import block
from l5d_audit import audit

ROOT = Path(__file__).resolve().parents[1]
SIZES = {"Smoke": 4, "Standard": 64, "Comprehensive": 1280}
LOCK = ROOT / "docs/l5d-lock.json"


def digest(data):
    return sha256(data).hexdigest()


def sources():
    paths = list(ROOT.glob("experiments/l5d*.py"))
    paths += [
        ROOT / p
        for p in (
            "experiments/lg4.py",
            "experiments/i66_search.py",
            "scripts/l5d.ps1",
            "docs/l5d-protocol.md",
            "experiments/test_l5d.py",
        )
    ]
    return {p.name: digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in paths}


def freeze(path, data):
    if path.exists():
        require(path.read_bytes() == data, "drift " + path.name)
        return
    tmp = path.with_suffix(".partial")
    tmp.write_bytes(data)
    tmp.replace(path)


def seed(profile, panel, i):
    return int(digest(pack(["L5D/1", profile, panel, i]))[:16], 16)


def rolling(row, k):
    return mean(row[f"window{k}.{n}"] for n in (16, 32, 64, 128, 256))


def develop():
    rows = [block(seed("Dev", "selection", i), i) for i in range(24)]
    windows = {k: mean(rolling(row, k) for row in rows) for k in (12, 8, 4)}
    fixed = {j: mean(row[f"read.fixed{j}"] for row in rows) for j in range(4)}
    print(windows, fixed)
    return dict(
        sources=sources(),
        window=max(windows, key=windows.get),
        fixed=max(fixed, key=fixed.get),
        development=[windows, fixed],
    )


def summarize(rows, lock):
    fixed = lock["fixed"]
    for row in rows:
        row["F03"] = rolling(row, 256) - rolling(row, lock["window"])
        row["F04"] = row["read.split"] - row[f"read.fixed{fixed}"]
        row["excess"] = row["wrongTrue"] - row["wrongFalse"]
    means = {k: mean(row[k] for row in rows) for k in rows[0]}
    keys = "F01 F03 F04 H3 repairProxy excess F08 F09 F11 F12".split()
    values = np.array([[row[k] for k in keys] for row in rows])
    rng = np.random.default_rng(40)
    draws = np.vstack(
        [
            values[rng.integers(len(rows), size=(100, len(rows)))].mean(axis=1)
            for _ in range(100)
        ]
    )
    ci = {}
    for j, k in enumerate(keys):
        alpha = 0.025 / (
            7 if k in ("F03", "F04", "H3", "repairProxy", "excess", "F12") else 1
        )
        ci[k] = np.quantile(draws[:, j], [alpha, 1 - alpha]).tolist()
    equivalent = sum(sum(r[f"unnecessary{x}"] for x in range(4)) for r in rows)
    counts = np.array(
        [
            [
                sum(r[f"{key}{x}"] for x in range(4))
                for key in ("unnecessary", "avoidable")
            ]
            for r in rows
        ]
    )
    means["F05"] = 1 - float(counts[:, 1].sum()) / equivalent if equivalent else None
    totals = np.vstack(
        [
            counts[rng.integers(len(rows), size=(100, len(rows)))].sum(axis=1)
            for _ in range(100)
        ]
    )
    usable = totals[totals[:, 0] > 0]
    ci["F05"] = (
        np.quantile(
            1 - usable[:, 1] / usable[:, 0], [0.025 / 7, 1 - 0.025 / 7]
        ).tolist()
        if len(usable)
        else None
    )
    means.update(dict.fromkeys(("F02", "F06", "F07", "F10")))
    return dict(n=len(rows), means=means, intervals=ci, equivalent=equivalent)


def run(root, mode, profile, lock):
    n = SIZES[profile]
    require(lock["sources"] == sources(), "source drift")
    require(shutil.disk_usage(root).free > 100 * 1024**2, "reserve 100 MiB")
    print(profile, n, "blocks x 2, one process, 100 MiB reserve", root, flush=True)
    if mode == "Preflight":
        return
    manifest = pack(
        dict(
            lock=lock,
            profile=profile,
            python=sys.version,
            numpy=np.__version__,
            host=platform.platform(),
        )
    )
    if mode != "Resume":
        require((root / "manifest.json").exists(), "no campaign")
    freeze(root / "manifest.json", manifest)
    sealed = (root / "complete.json").exists()
    start = perf_counter()
    reports = {}
    hashes = []
    for panel in ("primary", "confirmation"):
        rows = []
        for i in range(n):
            path = root / f"{panel}-{i:04}.json"
            key = seed(profile, panel, i)
            if not path.exists():
                require(mode == "Resume" and not sealed, "missing evidence")
                row = block(key, i)
                body = [key, row]
                freeze(path, pack([body, digest(pack(body))]))
            data = path.read_bytes()
            body, check = json.loads(data)
            require(
                check == digest(pack(body)) and body[0] == key, "checkpoint mismatch"
            )
            hashes.append(digest(data))
            audit(key, i, body[1])
            rows.append(body[1])
            if (i + 1) % 32 == 0:
                print(
                    panel,
                    i + 1,
                    n,
                    round(perf_counter() - start, 1),
                    "seconds",
                    flush=True,
                )
        reports[panel] = summarize(rows, lock)
    page = gallery().encode()
    summary = pack(reports)
    if mode != "Resume":
        require(
            sealed
            and (root / "summary.json").exists()
            and (root / "XXXV.html").exists(),
            "not sealed",
        )
    freeze(root / "summary.json", summary)
    freeze(root / "XXXV.html", page)
    freeze(
        root / "complete.json",
        pack([digest(manifest), digest(pack(hashes)), digest(summary), digest(page)]),
    )
    print("verified", round(perf_counter() - start, 2), "s")
    for p, report in reports.items():
        print(p, {k: v for k, v in report["means"].items() if k.startswith("F")})


if __name__ == "__main__":
    mode, profile = sys.argv[1:]
    if mode == "Develop":
        require(profile == "Smoke")
        freeze(LOCK, pack(develop()))
    else:
        require(
            mode in ("Preflight", "Resume", "Audit", "Analyze") and profile in SIZES
        )
        root = Path(os.environ["LOCALAPPDATA"]) / "Almagest" / "L5D-1" / profile
        require(not root.resolve().is_relative_to(ROOT))
        root.mkdir(parents=True, exist_ok=True)
        with (root / "run.lock").open("a+b") as handle:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            run(root, mode, profile, json.loads(LOCK.read_bytes()))
