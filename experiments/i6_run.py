# SPDX-License-Identifier: MPL-2.0
import os
import sys
import msvcrt
import platform
import shutil
import json
import random
from pathlib import Path
from time import perf_counter_ns as clock
from lg4_run import pack, require, digest, frozen, save, memory, np
from i6_plan import Worker, ROOT, BIN, PLAN, cases, job
from i6_audit import audit
from i6_structure import supplement
from i6_review import C, reduce_block, summarize

BASE = Path(os.environ["LOCALAPPDATA"]) / "Almagest/I6-1"


def config(profile):
    files = [
        *Path(__file__).parent.glob("i6_*.py"),
        ROOT / "scripts/i6.ps1",
        ROOT / "examples/investigate.rs",
        ROOT / "docs/i6-protocol.md",
        ROOT / "Cargo.lock",
        ROOT / "Cargo.toml",
        ROOT / "experiments/lg4.py",
        ROOT / "experiments/o1_art.py",
        ROOT / "docs/i6-addendum.md",
        ROOT / "experiments/lg4_run.py",
    ]
    pins = {p.name: digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in files}
    require(
        pins["i6-protocol.md"]
        == "bfeb3453b119d06f7a230606d51cc2d03a4eeaba7a14b30e6fea10413ef2b3ea",
        "registration drift",
    )
    require(
        json.loads((ROOT / "docs/i6-lock.json").read_bytes()) == pins,
        "source lock drift",
    )
    require(BIN.is_file(), "build release example")
    return dict(
        profile=profile,
        plan=list(PLAN[profile]),
        pins=pins,
        binary=digest(BIN.read_bytes()),
        python=sys.version,
        numpy=np.__version__,
        host=digest(platform.node().encode()),
        cpu=platform.processor(),
        os=platform.platform(),
    )


def roster(seed, profile):
    jobs = cases(seed, C)
    if profile == "Comprehensive":
        for d in range(4):
            for p in (13, 14):
                for m in ("ami", C, "passive", "random"):
                    jobs.append(
                        (
                            "linked" + str(p),
                            job(
                                seed * 100 + 70 + d * 2 + p - 13,
                                d,
                                p,
                                19,
                                m,
                                trace=True,
                            ),
                        )
                    )
    return jobs


def check(jobs, rows):
    for (_, j), row in zip(jobs, rows, strict=True):
        audit(j, row)


def stable(rows):
    return [dict(r, ledger=dict(r["ledger"], ns=0)) for r in rows]


def execute(worker, seed, jobs):
    start = clock()
    rows = worker.run([j for _, j in jobs])
    wall = clock() - start
    cold = {}
    order = ["ami", C]
    random.Random(seed).shuffle(order)
    for m in order:
        ix = [
            i
            for i, (group, j) in enumerate(jobs)
            if group == "heavy" and j["policy"] == m
        ]
        js = [jobs[i][1] for i in ix]
        t = clock()
        with Worker() as one:
            other = one.run(js)
            pack(other)
        cold[m] = clock() - t
        require(stable(other) == stable([rows[i] for i in ix]), "cold mismatch")
    check(jobs, rows)
    return dict(
        seed=seed,
        structure=supplement(seed),
        rows=rows,
        cold=cold,
        worker_ns=wall,
        python_memory=memory(),
    )


def run(root, mode, profile, stop=None):
    start = clock()
    count, panels = PLAN[profile]
    total = count * panels
    seal = root / "complete"
    existing = list(root.glob("*.block"))
    print(profile, len(existing), "/", total, "sealed", seal.exists(), flush=True)
    if mode == "Status":
        return
    cfg = config(profile)
    key = digest(pack(cfg))
    needed = 8 * max(0, total - len(existing)) + 128
    print(
        "reserve MiB",
        needed,
        "estimated seconds incl replay",
        round(total * 2.0),
        flush=True,
    )
    require(shutil.disk_usage(root).free >= needed * 2**20)
    write = mode == "Resume"
    if mode == "Preflight" and not (root / "manifest").exists():
        require(not existing and not seal.exists())
        return
    frozen(root / "manifest", cfg, write and not existing and not seal.exists())
    frozen(root / "opening", key, write and not existing and not seal.exists())
    if mode == "Preflight":
        return
    hashes = []
    reports = {}
    with Worker() as worker:
        for panel in range(panels):
            name = ("primary", "confirmation")[panel] if panels > 1 else "development"
            reductions = []
            structural = []
            costs = []
            for i in range(count):
                path = root / f"{name}-{i:03}.block"
                seed = (
                    {"Smoke": 38100, "Standard": 382000, "Comprehensive": 3830000}[
                        profile
                    ]
                    + 1000 * panel
                    + i
                )
                jobs = roster(seed, profile)
                if not path.exists():
                    require(write and not seal.exists(), "incomplete campaign")
                    require(len(hashes) != stop, "interruption")
                    block = execute(worker, seed, jobs)
                    save(path, [digest(key.encode() + pack(block)), block])
                h, block = json.loads(path.read_bytes())
                require(
                    block["seed"] == seed and h == digest(key.encode() + pack(block)),
                    "block drift",
                )
                hashes.append(h)
                rows = block["rows"]
                check(jobs, rows)
                require(supplement(seed) == block["structure"], "structure drift")
                structural.append(block["structure"])
                costs.append(
                    (block["worker_ns"], block["python_memory"], path.stat().st_size)
                )
                if mode in ("Resume", "Audit"):
                    require(
                        stable(rows) == stable(worker.run([j for _, j in jobs])),
                        "replay failed",
                    )
                reductions.append(reduce_block(jobs, rows, block["cold"]))
                if i == 0 or (i + 1) % 8 == 0 or i + 1 == count:
                    print(
                        name,
                        i + 1,
                        count,
                        "elapsed s",
                        round((clock() - start) / 1e9, 1),
                        flush=True,
                    )
            reports[name] = summarize(reductions, profile == "Comprehensive")
            reports[name]["structural_verified"] = {
                k: sum(b[k]["verified"] for b in structural) / count
                for k in structural[0]
            }
            reports[name]["physical"] = dict(
                worker_ns=sum(c[0] for c in costs),
                max_python_bytes=max(c[1] for c in costs),
                block_bytes=sum(c[2] for c in costs),
            )
    if profile == "Comprehensive":
        for k in reports["primary"]["hypotheses"]:
            for v in reports.values():
                v["hypotheses"][k]["both_pass"] = all(
                    panel["hypotheses"][k]["decision"] == "pass"
                    for panel in reports.values()
                )
    require(len(list(root.glob("*.block"))) == total and config(profile) == cfg)
    frozen(root / "summary.json", reports, write and not seal.exists())
    frozen(
        seal, dict(blocks=digest(pack(hashes)), summary=digest(pack(reports))), write
    )
    for name, r in reports.items():
        print(
            name, {k: round(v[0], 4) if v else None for k, v in r["forecast"].items()}
        )
    print("verified", root / "summary.json")


def main():
    mode, profile = sys.argv[1:]
    require(profile in PLAN)
    if mode == "History":
        from i6_history import history

        return history()
    if mode == "Inspect":
        with Worker() as w:
            j = job(38122, 0, 1, 8, "ami", trace=True)
            r = w.run([j])[0]
            audit(j, r)
            print(json.dumps(dict(job=j, trace=r), indent=2))
        return
    root = (BASE / profile).resolve()
    require(
        root.parent == BASE.resolve()
        and not any((p / ".git").exists() for p in [root, *root.parents])
    )
    root.mkdir(parents=True, exist_ok=True)
    with (BASE / "writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        if mode == "Gallery":
            from i6_gallery import gallery

            return gallery(BASE)
        run(root, mode, profile)


if __name__ == "__main__":
    main()
