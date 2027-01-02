# SPDX-License-Identifier: MPL-2.0
from pathlib import Path
from hashlib import sha256
import json
import os
import sys
import shutil
import platform
import time
import msvcrt
import zlib
import numpy as np
from i6_plan import ROOT, BIN, Worker, require
from i66_block import block
from lg4_run import memory
from i66_gallery import gallery, verified_history
from i66_review import reduce_panel, validate

SIZES = {"Smoke": 4, "Standard": 64, "Comprehensive": 1280, "Extended": 2560}


def pack(data):
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(data):
    return sha256(data).hexdigest()


def pins():
    files = [
        *ROOT.glob("experiments/i66_*.py"),
        ROOT / "scripts/i66.ps1",
        ROOT / "docs/i66-protocol.md",
        ROOT / "docs/i66-lock.md",
        ROOT / "Cargo.lock",
        ROOT / "Cargo.toml",
        ROOT / "examples/investigate.rs",
        *(
            ROOT / "experiments" / name
            for name in ("i6_plan.py", "i6_audit.py", "lg4.py", "lg4_run.py")
        ),
    ]
    return {p.name: digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in files}


def write(path, data):
    tmp = path.with_suffix(path.suffix + ".pending")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def freeze(path, data):
    if path.exists():
        require(path.read_bytes() == data, "registration or output drift: " + path.name)
    else:
        write(path, data)


def stable(rows):
    return [{k: v for k, v in a.items() if not k.endswith(".ns")} for a in rows]


def read(path, key):
    payload = zlib.decompress(path.read_bytes())
    header, data = json.loads(payload)
    require(header == digest(pack([key, data])), "block drift")
    return data


def run(root, mode, profile, stop=None):
    lock = pins()
    require(
        lock == json.loads((ROOT / "docs/i66-lock.json").read_bytes()), "source drift"
    )
    smoke = profile == "Smoke"
    panels = ["engineering"] if smoke else ["primary", "confirmation"]
    size = SIZES[profile]
    count = size * len(panels)
    reserve = 64 + count // 3
    print(
        profile,
        count,
        "blocks | reserve MiB",
        reserve,
        "| estimated seconds including replay",
        round(count * 2.1),
    )
    require(shutil.disk_usage(root).free > reserve * 1048576, "storage")
    config = dict(
        profile=profile,
        source=lock,
        binary=digest(BIN.read_bytes()),
        python=sys.version,
        numpy=np.__version__,
        platform=platform.platform(),
        processor=platform.processor(),
    )
    if mode == "Preflight":
        return
    # Separate deterministic namespaces. Materialise only on explicit launch.
    seeds = {
        p: [int(digest(pack(["I66/1", profile, p, i]))[:14], 16) for i in range(size)]
        for p in panels
    }
    all_ids = [s + d * 100 for ids in seeds.values() for s in ids for d in range(4)]
    require(len(set(all_ids)) == len(all_ids))
    manifest = pack([config, seeds])
    if mode != "Resume":
        require((root / "registration.json").exists(), "no registered campaign")
    freeze(root / "registration.json", manifest)
    key = digest(manifest)

    def path(p, i):
        return root / f"{p}-{i:04}.block"

    start = time.perf_counter()
    completed = sum(path(p, i).exists() for p in panels for i in range(size))
    print(completed, "existing blocks", flush=True)
    if mode == "Status":
        return
    if mode == "Resume" and completed < count:
        require(not (root / "complete.json").exists(), "sealed campaign incomplete")
        with Worker() as w:
            for p in panels:
                for i, s in enumerate(seeds[p]):
                    dest = path(p, i)
                    if dest.exists():
                        read(dest, [key, p, i])
                        continue
                    rows = block(s, w, True, profile == "Extended")
                    for row in rows:
                        validate(row)
                    write(
                        dest,
                        zlib.compress(pack([digest(pack([[key, p, i], rows])), rows])),
                    )
                    completed += 1
                    if completed % 16 == 0 or smoke:
                        print(
                            p,
                            i + 1,
                            "/",
                            size,
                            "elapsed",
                            round(time.perf_counter() - start, 1),
                            flush=True,
                        )
                    if completed == stop:
                        raise InterruptedError("mock interruption")
    require(completed == count, "incomplete")

    def stream(p):
        for i in range(size):
            yield read(path(p, i), [key, p, i])

    if mode in ("Resume", "Audit"):
        with Worker() as w:
            for p in panels:
                for i, rows in enumerate(stream(p)):
                    s = seeds[p][i]
                    require(
                        stable(rows)
                        == stable(block(s, w, True, profile == "Extended")),
                        "replay drift",
                    )
                    for d, a in enumerate(rows):
                        history = verified_history(s + 100 * d, d, "rich", "return")
                        require(
                            a["return.16.rich.service"]
                            == int(all(history[-1]["verified"]))
                        )
                        require(
                            a["return.16.rich.correct"]
                            == sum(
                                h["verified"][j]
                                for h in history
                                for j in h["challenge"]
                            )
                        )
                    if i % 32 == 0:
                        print("audited", p, i + 1, flush=True)
    else:
        require((root / "complete.json").exists(), "audit required")
    results = {p: reduce_panel(stream(p), smoke) for p in panels}
    if not smoke:
        results["replicated"] = {
            k: all(results[p]["forecast"][k]["pass"] for p in panels)
            for k, v in results["primary"]["forecast"].items()
            if "pass" in v
        }
    for p in panels:
        print(
            p,
            {
                k: None if v["value"] is None else round(v["value"], 2)
                for k, v in results[p]["forecast"].items()
            },
        )
    summary = pack(results)
    page = gallery(seeds[panels[0]][0]).encode()
    seal = pack(
        dict(
            registration=key,
            summary=digest(summary),
            gallery=digest(page),
            blocks=digest(
                pack(
                    [
                        digest(path(p, i).read_bytes())
                        for p in panels
                        for i in range(size)
                    ]
                )
            ),
        )
    )
    if (root / "complete.json").exists():
        require((root / "complete.json").read_bytes() == seal, "seal drift")
    freeze(root / "summary.json", summary)
    freeze(root / "XXXIV.html", page)
    freeze(root / "complete.json", seal)
    print("peak Python working set MiB", round(memory() / 1048576, 1))
    print("verified", root, "elapsed", round(time.perf_counter() - start, 2))


if __name__ == "__main__":
    action, name = sys.argv[1:]
    require(
        action in ("Resume", "Preflight", "Audit", "Analyze", "Status")
        and name in SIZES
    )
    folder = Path(os.environ["LOCALAPPDATA"]) / "Almagest" / "I66-1" / name
    folder.mkdir(parents=True, exist_ok=True)
    require(not folder.resolve().is_relative_to(ROOT))
    with (folder / "run.lock").open("a+b") as handle:
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        run(folder, action, name)
