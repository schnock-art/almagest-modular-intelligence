# SPDX-License-Identifier: MPL-2.0
import sys
import os
import shutil
import json
import msvcrt
from pathlib import Path
from time import monotonic
from lg4_run import pin, save, frozen, memory, digest, pack, require
from night_world import ROOT, BIN, Worker
from night_trial import block
from night_review import reduce_panel

BASE = Path(os.environ["LOCALAPPDATA"]) / "Almagest/Night-1"
PLAN = {
    "Smoke": (370000, 2),
    "Standard": (3700000, 16),
    "Comprehensive": (37000000, 96),
}


def configuration(profile):
    require(BIN.is_file(), "Build with cargo build --release --example night")
    files = [
        *Path(__file__).parent.glob("night*.py"),
        ROOT / "examples/night.rs",
        ROOT / "scripts/night.ps1",
        ROOT / "docs/night-protocol.md",
        ROOT / "docs/night-lock.md",
        ROOT / "Cargo.lock",
        BIN,
    ]
    return dict(
        profile=profile,
        plan=list(PLAN[profile]),
        legacy=pin("Overnight"),
        files={
            p.name: digest(
                p.read_bytes() if p == BIN else p.read_bytes().replace(b"\r\n", b"\n")
            )
            for p in files
        },
    )


def stable(record):
    return [
        dict((k, v) for k, v in case.items() if k != "timing")
        for case in record["cases"]
    ]


def run(root, mode, profile, stop=None):
    start = monotonic()
    first, count = PLAN[profile]
    panels = ["development"] if profile == "Smoke" else ["primary", "confirmation"]
    if mode == "Status":
        print(
            profile,
            len(list(root.glob("*.block"))),
            "/",
            count * len(panels),
            "sealed" if (root / "complete").exists() else "unsealed",
        )
        return
    config = configuration(profile)
    require(shutil.disk_usage(root).free > 512 * 2**20, "need 512 MiB free")
    key = digest(pack(config))
    print(profile, key, flush=True)
    if mode == "Preflight":
        return
    write = mode == "Resume"
    seal = root / "complete"
    if any(root.glob("*.block")) or seal.exists():
        require(
            (root / "manifest").exists() and (root / "opening").exists(),
            "missing manifest or opening",
        )
    frozen(root / "manifest", config, write)
    frozen(root / "opening", key, write)
    summary = {}
    hashes = []
    used = 0
    from contextlib import nullcontext

    with Worker() if mode != "Analyze" else nullcontext() as worker:
        for index, panel in enumerate(panels):
            records = []
            for i in range(count):
                require(
                    monotonic() - start < 3600
                    and memory() < 2**31
                    and used < 512 * 2**20
                    and len(hashes) != stop,
                    "partial run, Resume",
                )
                seed = first + index * 10000 + i
                path = root / f"{panel}-{i:03}.block"
                if not path.exists():
                    require(
                        write and not seal.exists(), "incomplete, Resume before audit"
                    )
                    r = block(worker, seed)
                    save(path, [digest(key.encode() + pack(r)), r])
                h, r = json.loads(path.read_bytes())
                require(
                    r["seed"] == seed and h == digest(key.encode() + pack(r)),
                    f"drift {path.name}",
                )
                if mode == "Audit":
                    require(
                        stable(r) == stable(block(worker, seed)), f"replay {path.name}"
                    )
                hashes.append(h)
                records.append(r)
                used += path.stat().st_size
                if (i + 1) % 8 == 0:
                    print(panel, i + 1, count, flush=True)
            summary[panel] = reduce_panel(records)
    require(config == configuration(profile), "environment drift")
    frozen(seal, dict(blocks=digest(pack(hashes)), panels=summary), write)
    for name, data in summary.items():
        print(name, json.dumps(data["scores"]))
    print(
        "sealed",
        len(hashes),
        "seconds",
        round(monotonic() - start, 3),
        "bytes",
        used,
        "Python peak RSS",
        memory(),
    )
    return summary


def main():
    mode, profile = sys.argv[1:]
    mode, profile = mode.title(), profile.title()
    require(
        profile in PLAN
        and mode
        in ("Preflight", "Status", "Resume", "Audit", "Analyze", "Gallery", "History")
    )
    root = (BASE / profile).resolve()
    require(
        root.parent == BASE.resolve()
        and not any((p / ".git").exists() for p in [root, *root.parents])
    )
    if mode == "Status":
        return run(root, mode, profile)
    root.mkdir(parents=True, exist_ok=True)
    with (BASE / "writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        if mode == "Gallery":
            from night_gallery import gallery

            return gallery(BASE)
        if mode == "History":
            from night_history import historical

            return historical(BASE.parent / "LG4-1.1")
        run(root, mode, profile)


if __name__ == "__main__":
    main()
