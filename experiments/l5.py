# SPDX-License-Identifier: MPL-2.0
"""Operator-only research runner. Model and evaluation checkpoints are atomic units."""

import os
# ruff: noqa: E402

for var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[var] = "1"
import hashlib
import json
import sys
import platform
import shutil
import io
import msvcrt
from pathlib import Path
from time import perf_counter_ns as clock
import numpy as np
import l5_data as d
from l5_model import fit, score
from l5_report import reduce_runs

HERE = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pack(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def stable(row):
    return {
        k: (
            {name: x for name, x in v.items() if name not in ("pair_ns", "t")}
            if isinstance(v, dict)
            else v
        )
        for k, v in row.items()
    }


class Run:
    def __init__(self, mode, profile, root, ram, disk):
        self.mode = mode
        smoke = profile == "Smoke"
        self.blocks, self.evalblocks, self.epochs = {
            "Smoke": (12, 4, 4),
            "Standard": (44, 8, 12),
            "Comprehensive": (420, 32, 16),
        }[profile]
        self.seeds = [31] if smoke else [31, 32, 33]
        self.panel = "mock" if smoke else "held"
        self.widths = [409, 4096] if smoke else [409, 4096, 40960]
        root = Path(root).resolve()
        d.require(
            not any((p / ".git").exists() for p in [root, *root.parents]),
            "use external evidence root",
        )
        self.path = root / profile
        self.path.mkdir(parents=True, exist_ok=True)
        self.lock = (root / "writer.lock").open("a+b")
        msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
        need = {"Smoke": 16, "Standard": 80, "Comprehensive": 300}[profile]
        d.require(
            ram >= 512 and disk >= need and shutil.disk_usage(root).free > need * 2**20,
            "insufficient budget",
        )
        files = [
            *HERE.glob("l5*.py"),
            HERE / "language.py",
            HERE / "b1.py",
            HERE / "a3_external.py",
            HERE / "m314_store.py",
            *HERE.parent.glob("docs/l5?-protocol.md"),
            HERE.parent / "scripts/l5.ps1",
        ]
        self.manifest = dict(
            profile=profile,
            source={p.name: digest(p.read_bytes()) for p in files},
            python=sys.version,
            numpy=np.__version__,
            processor=platform.processor(),
            os=platform.platform(),
            threads=1,
            gpu=0,
            vram=0,
            ram=ram,
            disk=disk,
            blocks=self.blocks,
            evaluation=self.evalblocks,
            epochs=self.epochs,
            widths=self.widths,
            seeds=self.seeds,
            rights={"ABC": "original local train split only", "DEF": "excluded"},
            schema="ami.goal.v1",
        )
        self.pin = digest(pack(self.manifest))
        self.check("manifest", self.manifest)

    def read(self, name):
        obj = json.loads((self.path / name).read_bytes())
        d.require(
            obj["hash"] == digest(self.pin.encode() + pack(obj["data"])),
            "checkpoint mismatch " + name,
        )
        return obj["data"]

    def check(self, name, data):
        path = self.path / name
        if path.exists():
            d.require(self.read(name) == data, "changed " + name)
        else:
            tmp = path.with_suffix(".pending")
            tmp.write_bytes(
                pack(dict(data=data, hash=digest(self.pin.encode() + pack(data))))
            )
            tmp.replace(path)
        return data

    def cached(self, name, make):
        if (self.path / name).exists():
            return self.read(name)
        t = clock()
        data = make()
        ns = clock() - t
        print(name, round(ns / 1e9, 3), "s", flush=True)
        if name == "data" and not (self.path / "generation_ns").exists():
            self.check("generation_ns", ns)
        return self.check(name, data)

    def dataset(self):
        return list(d.rows("train", self.blocks)) + list(d.rows("dev", 2))

    def model(self, name, width, seed, epochs, arm="typed", screen=False, limit=None):
        def build():
            w, meta = fit(
                self.train[:limit], self.dev, width, seed, epochs, arm, screen
            )
            stream = io.BytesIO()
            np.save(stream, w, allow_pickle=False)
            data = stream.getvalue()
            dest = self.path / (name + ".npy")
            tmp = dest.with_suffix(".part")
            tmp.write_bytes(data)
            tmp.replace(dest)
            return dict(
                **meta,
                width=width,
                seed=seed,
                arm=arm,
                hash=digest(data),
                size=len(data),
            )

        return self.cached(name, build)

    def load(self, name):
        t = clock()
        data = (self.path / (name + ".npy")).read_bytes()
        d.require(digest(data) == self.read(name)["hash"], "weight drift")
        model = np.load(io.BytesIO(data), allow_pickle=False)
        if (
            self.mode in ("Smoke", "Evaluate")
            and not (self.path / (name + "-load")).exists()
        ):
            self.check(name + "-load", clock() - t)
        return model

    def names(self, seed):
        return {
            a: f"{seed}-{a}"
            for a in (
                "small",
                "large",
                "typed",
                "direct",
                "repeat",
                *(["wide"] if self.panel == "held" else []),
            )
        }

    def panels(self):
        records = list(d.rows("fresh", self.evalblocks)) + list(
            d.rows(self.panel, self.evalblocks)
        )
        d.verify(self.train + self.dev + records)

        def norm(q):
            return "".join(c for c in q.lower() if c.isalpha())

        def grams(q):
            return {q[j : j + 3] for j in range(len(q) - 2)}

        known = {norm(r["q"]) for r in self.train + self.dev}
        unique = {norm(r["q"]) for r in records if r["key"].split("/")[2] == self.panel}
        sets = list(map(grams, known))
        near = sum(
            any(len(g & s) >= 0.85 * len(g | s) for s in sets)
            for g in map(grams, unique)
        )
        self.check(
            "overlap", dict(exact=len(unique & known), near=near, unique=len(unique))
        )
        d.require(self.panel == "mock" or not unique & known, "held overlap")
        return records

    def run(self, mode):
        if mode == "Smoke":
            d.require(self.panel == "mock", "Smoke only")
            for stage in "Generate Verify Screen Train Evaluate Audit Analyze".split():
                self.run(stage)
            return
        if mode in ("Environment", "Inventory", "Preflight"):
            return print(self.manifest)
        if mode == "Teacher":
            return print("F12 unavailable. No authorised qualified material.")
        if mode == "Status":
            return print(sorted(p.name for p in self.path.iterdir()))
        if mode == "Generate":
            self.cached("data", self.dataset)
            return
        data = self.read("data")
        if mode == "Verify":
            t = clock()
            d.require(data == self.dataset(), "regeneration mismatch")
            d.verify(data)
            if not (self.path / "verification_ns").exists():
                self.check("verification_ns", clock() - t)
            return print(
                self.check(
                    "verified", dict(hash=digest(pack(data)), accepted=len(data))
                )
            )
        d.require(self.read("verified")["hash"] == digest(pack(data)), "unverified")
        self.train, self.dev = data[:-48], data[-48:]
        if mode in ("Develop", "Screen"):
            models = [
                self.model("dev-" + str(w), w, 17, self.epochs, screen=True)
                for w in self.widths
            ]
            if mode == "Screen":
                best = max(models, key=lambda m: m["score"])
                for n in [96, 288, 1056]:
                    if n < len(self.train):
                        self.model(
                            f"volume-{n}", best["width"], 17, best["epoch"], limit=n
                        )
                print(
                    self.check(
                        "selection",
                        dict(
                            width=best["width"],
                            epoch=best["epoch"],
                            scores=[m["score"] for m in models],
                        ),
                    )
                )
            return
        choice = self.read("selection")
        width = choice["width"]
        if mode == "Train":
            frozen = {}
            for seed in self.seeds:
                for arm, name in self.names(seed).items():
                    size = {"small": 409, "large": 4096, "wide": 40960}.get(arm, width)
                    frozen[name] = self.model(name, size, seed, choice["epoch"], arm)[
                        "hash"
                    ]
            self.check("frozen", frozen)
            return
        frozen = self.read("frozen")
        if mode == "Demo":
            from l5_gallery import exhibit

            return exhibit(self.load("31-typed"), self.path)
        if mode == "Analyze":
            audit = self.read("audit")
            runs = [self.read(f"run-{s}") for s in self.seeds]
            d.require(audit == digest(pack(runs)), "audit stale")
            summary = reduce_runs(runs)
            summary.update(
                profile=self.manifest["profile"],
                selection=choice,
                overlap=self.read("overlap"),
                generation_ns=self.read("generation_ns"),
                verification_ns=self.read("verification_ns"),
                training_ns=sum(self.read(name)["ns"] for name in frozen),
                median_load_ns=float(
                    np.median([self.read(name + "-load") for name in frozen])
                ),
                development={
                    p.name: self.read(p.name)["score"]
                    for p in self.path.iterdir()
                    if p.name.startswith(("volume-", "dev-")) and not p.suffix
                },
                energy=None,
            )
            return print(json.dumps(self.check("summary", summary), indent=2))
        d.require(mode in ("Audit", "Evaluate"), "unknown stage")
        if mode == "Audit":
            d.require(data == self.dataset(), "dataset drift")
            for s in self.seeds:
                self.read(f"run-{s}")
        for name, h in frozen.items():
            d.require(
                digest((self.path / (name + ".npy")).read_bytes()) == h,
                "damaged frozen model",
            )
        if self.panel == "held":
            self.check("../opening", self.manifest["profile"])
        records = self.panels()
        runs = []
        for s in self.seeds:
            weights = {"native": None, "bridge": None, "mode": None}
            for arm, name in self.names(s).items():
                d.require(frozen[name] == self.read(name)["hash"], "freeze drift")
                weights[arm] = self.load(name)

            def compute():
                return [score(r, weights, r["key"].split("/")[2]) for r in records]

            if mode == "Evaluate":
                self.cached(f"run-{s}", compute)
            else:
                saved = self.read(f"run-{s}")
                from l5_audit import validate

                validate(records, saved)
                d.require(
                    list(map(stable, saved)) == list(map(stable, compute())),
                    "replay drift",
                )
                runs.append(saved)
        if mode == "Audit":
            print("replay OK", self.check("audit", digest(pack(runs))))


if __name__ == "__main__":
    mode, profile, root, ram, disk = sys.argv[1:]
    Run(mode, profile, root, int(ram), int(disk)).run(mode)
