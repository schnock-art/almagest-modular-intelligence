# SPDX-License-Identifier: MPL-2.0
# ruff: noqa: E402
import os
import sys
import json
import platform
import shutil
import msvcrt
import ctypes
import hashlib
from pathlib import Path
from time import monotonic

for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[var] = "1"
import numpy as np
from wort_run import previous, sha
from lg4 import require, pack
from lg4_trial import run
from lg4_audit import summary

HERE = Path(__file__).resolve().parent
BASE = Path(os.environ["LOCALAPPDATA"]) / "Almagest/LG4-1.1"
PLAN = {"Smoke": (36, 4), "Study": (360000, 256), "Overnight": (3600000, 2048)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pin(profile):
    old, f = previous()
    weights = {}
    for s in ("51", "52", "53"):
        data = (old / f"{s}-96.npy").read_bytes()
        require(sha(data) == f["models"][s]["96"]["hash"], "weight drift")
        weights[s] = [digest(data), len(data)]
    files = [
        *HERE.glob("lg4*.py"),
        HERE / "wort_run.py",
        HERE / "wort_flower.py",
        HERE.parent / "scripts/lg4.ps1",
        HERE.parent / "docs/lg4-protocol.md",
        HERE.parent / "docs/lg4-diagnostics.md",
    ]
    return dict(
        profile=profile,
        plan=list(PLAN[profile]),
        python=sys.version,
        numpy=np.__version__,
        machine=platform.platform(),
        cpu=platform.processor(),
        weights=weights,
        files={p.name: digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in files},
    )


def save(path, data):
    tmp = path.with_suffix(".partial")
    with tmp.open("wb") as f:
        f.write(pack(data))
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


def frozen(path, data, write):
    if path.exists():
        require(path.read_bytes() == pack(data), f"drift {path.name}")
    else:
        require(write, f"missing {path.name}")
        save(path, data)


def memory():
    counters = (ctypes.c_size_t * 16)()
    counters[0] = 8 + 8 * ctypes.sizeof(ctypes.c_size_t)
    require(
        ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.c_void_p(-1), ctypes.byref(counters), counters[0]
        ),
        "memory",
    )
    return counters[8 // ctypes.sizeof(ctypes.c_size_t)]


def stable(r):
    return {
        **{
            k: r[k]
            for k in (
                "seed",
                "size",
                "depth",
                "edges",
                "active",
                "storage",
                "outputs",
                "risks",
                "chains",
                "invalid",
            )
        },
        "boundaries": [v[:3] for v in r["boundaries"]],
        "repair": {k: v[1:] for k, v in r["repair"].items()},
        "transfer": {k: [*v[:2], v[-1]] for k, v in r["transfer"].items()},
        "learning": {k: [*v[:2], v[-1]] for k, v in r["learning"].items()},
    }


def campaign(root, mode, profile, minutes, ram, stop=None):
    start = monotonic()
    seed, n = PLAN[profile]
    if mode == "Status":
        print(
            profile,
            len(list(root.glob("*.block"))),
            "/",
            n,
            "sealed" if (root / "complete").exists() else "unsealed",
        )
        return
    config = pin(profile)
    require(mode in ("Preflight", "Resume", "Audit", "Analyze"))
    require(shutil.disk_usage(root.parent).free > 1024**3, "need 1 GiB free")
    print(profile, n, "families", digest(pack(config)), flush=True)
    if mode == "Preflight":
        return
    write = mode == "Resume"
    if (root / "complete").exists() or any(root.glob("*.block")):
        require(
            (root / "opening").exists() and (root / "manifest").exists(), "lost opening"
        )
    frozen(root / "manifest", config, write)
    key = digest(pack(config))
    frozen(root / "opening", key, write)
    records = []
    hashes = []
    used = 0
    for i in range(n):
        if monotonic() - start >= minutes * 60 or memory() > ram * 2**30 or i == stop:
            raise RuntimeError("partial, Resume required")
        path = root / f"{i:05}.block"
        if not path.exists():
            require(write and not (root / "complete").exists(), "incomplete")
            r = run(seed + i)
            save(path, [digest(key.encode() + pack(r)), r])
        h, r = json.loads(path.read_bytes())
        require(
            r["seed"] == seed + i and h == digest(key.encode() + pack(r)), "block drift"
        )
        if mode == "Audit":
            require(pack(stable(r)) == pack(stable(run(seed + i))), "replay")
        hashes.append(h)
        used += path.stat().st_size
        require(used < 10 * 2**30, "storage")
        records.append(r)
    require(pin(profile) == config, "changed during run")
    result = summary(records)
    require(
        memory() <= ram * 2**30 and monotonic() - start < minutes * 60,
        "budget exhausted before seal",
    )
    frozen(root / "complete", dict(blocks=digest(pack(hashes)), summary=result), write)
    print(
        "COMPLETE",
        profile,
        "seconds",
        round(monotonic() - start, 3),
        "block bytes",
        used,
        "peak RSS",
        memory(),
    )
    print(json.dumps(result))
    if write and not (root / "resources").exists():
        save(
            root / "resources",
            dict(
                final_invocation_seconds=monotonic() - start,
                peak_rss=memory(),
                bytes=used,
                minutes=minutes,
                ram_gib=ram,
            ),
        )


def main():
    mode, profile, minutes, ram = sys.argv[1:]
    profile = profile.title()
    mode = mode.title()
    root = (BASE / profile).resolve()
    require(not any((p / ".git").exists() for p in (root, *root.parents)))
    if mode == "Status":
        return campaign(root, mode, profile, int(minutes), int(ram))
    require(root.parent == BASE.resolve() and profile in PLAN)
    root.mkdir(parents=True, exist_ok=True)
    with (BASE / "writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        if mode == "Gallery":
            from lg4_gallery import exhibit

            return exhibit(BASE)
        if mode in ("Fetch", "External"):
            from lg4_external import external

            before = monotonic()
            external(BASE, mode)
            print(mode, "seconds", round(monotonic() - before, 3), "peak RSS", memory())
            return
        campaign(root, mode, profile, int(minutes), int(ram))


if __name__ == "__main__":
    main()
