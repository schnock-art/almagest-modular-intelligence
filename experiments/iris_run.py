# SPDX-License-Identifier: MPL-2.0
"""One local study opening. All persistence under a dedicated root."""

# ruff: noqa: E402
import os

for var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[var] = "1"
from time import perf_counter_ns as now
from pathlib import Path
import io
import json
import platform
import shutil
import sys
import msvcrt
import numpy as np
from rose_history import pack, sha
from iris_world import check, DIMS, lessons, catalog, held, verify, worlds
from iris_learn import train, Model, select
from iris_trial import run, panel, stable, audit_panel, direct_train
from iris_reduce import reduce
from iris_cost import study, extrapolate

HERE = Path(__file__).resolve().parent


class Study:
    def __init__(self, profile, root):
        self.start = now()
        self.smoke = profile == "Smoke"
        self.seeds = [51] if self.smoke else [51, 52, 53]
        self.path = (Path(root) / profile).resolve()
        check(
            not any(
                (p / ".git").exists()
                or (p / "opening").exists()
                and p != self.path
                or p.name.lower() in ("l5-1", "l5b1-1")
                for p in [self.path, *self.path.parents]
            ),
            "use isolated root",
        )
        self.path.mkdir(parents=True, exist_ok=True)
        self.lock = (self.path / "writer.lock").open("a+b")
        msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
        files = [
            *HERE.glob("iris_*.py"),
            *[
                HERE / f"{name}.py"
                for name in "language b1 a3_external m314_store rose_models rose_history rose_panel l5_audit l5_data l5_model".split()
            ],
            HERE.parent / "docs/iris-protocol.md",
            HERE.parent / "scripts/iris.ps1",
        ]
        self.manifest = dict(
            source={p.name: sha(p.read_bytes()) for p in files},
            profile=profile,
            python=sys.version,
            numpy=np.__version__,
            os=platform.platform(),
            cpu=platform.processor(),
            threads=1,
            gpu=0,
            seeds=self.seeds,
            rights="local synthetic only",
        )
        self.pin = sha(pack(self.manifest))
        self.put("manifest", self.manifest)

    def file(self, k):
        return self.path / k

    def save(self, k, b):
        check(
            now() - self.start < 600 * 10**9, "ten-minute invocation budget, use Resume"
        )
        check(
            sum(p.stat().st_size for p in self.path.iterdir() if p.is_file()) + len(b)
            < 512 * 2**20,
            "disk budget",
        )
        p = self.file(k)
        if p.exists():
            check(p.read_bytes() == b, "changed " + k)
        else:
            temp = self.file(k + ".partial")
            temp.write_bytes(b)
            temp.replace(p)

    def put(self, k, d):
        self.save(k, pack(dict(data=d, hash=sha(self.pin.encode() + pack(d)))))
        return d

    def read(self, k):
        obj = json.loads(self.file(k).read_bytes())
        check(obj["hash"] == sha(self.pin.encode() + pack(obj["data"])), "drift " + k)
        return obj["data"]

    def cache(self, k, make):
        if not self.file(k).exists():
            t = now()
            self.put(k, make())
            print(k, round((now() - t) / 1e9, 3), "s", flush=True)
        return self.read(k)

    def fit(self, s, k):
        t = now()
        if k == "direct":
            w = direct_train(s)
            info = dict(bytes=w.nbytes, allocated=w.size)
        else:
            n = 384 if k == "aug" else int(k)
            w, info = train(n, s, aug=k == "aug")
        stream = io.BytesIO()
        np.save(stream, w, allow_pickle=False)
        data = stream.getvalue()
        self.save(f"{s}-{k}.npy", data)
        return dict(**info, hash=sha(data), ns=now() - t, size=len(data))

    def load(self, s, k, m):
        data = self.file(f"{s}-{k}.npy").read_bytes()
        check(sha(data) == m["hash"], "bad weights")
        w = np.load(io.BytesIO(data), allow_pickle=False)
        if k == "direct":
            return w
        return Model(w, 384 if k == "aug" else int(k), s)

    def verify_data(self):
        out = {}
        for size in DIMS:
            cats = catalog(size)
            used = set(g for q, g, r in lessons(size))
            check(
                len(set(cats)) == size
                and all(held(g) == (g not in used) for g in cats),
                "split",
            )
            for j, n in enumerate(DIMS[size]):
                check({g[j] for g in used} == set(range(n)), "unseen primitive")
            for g in cats:
                verify(g, worlds("verify/" + str(g)))
            out[str(size)] = dict(
                possible=size,
                valid=size,
                executed=size,
                train=len(used),
                held=size - len(used),
                source=sha(pack(list(lessons(size)))),
            )
        return out

    def modelset(self, s, freeze):
        return {k: self.load(s, k, v) for k, v in freeze["models"][str(s)].items()}

    def run(self, mode):
        if mode == "Status":
            return print(sorted(x.name for x in self.path.iterdir()))
        if mode in ("DryRun", "Preflight"):
            check(
                shutil.disk_usage(self.path).free >= 512 * 2**20,
                "512 MiB free required",
            )
            print(
                "CPU threads 1, no GPU, plan 1 GiB RAM, 512 MiB disk, 5 min Study",
                self.pin,
            )
            if mode == "Preflight":
                print(self.cache("inventory", self.verify_data)["384"])
            return
        if mode in ("Resume", "Smoke"):
            check(mode != "Smoke" or self.smoke, "Smoke only")
            for step in "Preflight Develop Train Freeze Evaluate Audit Analyze".split():
                self.run(step)
            return
        self.read("inventory")
        if mode == "Develop":
            self.cache("scaling", study)
            for s in self.seeds:
                for k in ("384", "aug"):
                    self.cache(f"{s}-{k}", lambda: self.fit(s, k))

                def score():
                    return select(
                        *[
                            self.load(s, k, self.read(f"{s}-{k}"))
                            for k in ("384", "aug")
                        ]
                    )

                self.cache(f"dev-{s}", score)
            return
        scores = [self.read(f"dev-{s}") for s in self.seeds]

        def best(arms):
            return max(arms, key=lambda a: sum(v[a] for v in scores))

        choice = dict(direct=best(["flat", "slot"]), robust=best(["repair", "augment"]))
        keys = list(map(str, DIMS)) + ["aug", "direct"]
        if mode == "Train":
            for s in self.seeds:
                for k in keys:
                    self.cache(f"{s}-{k}", lambda: self.fit(s, k))
            return
        if mode == "Freeze":
            freeze = dict(
                choice=choice,
                models={
                    str(s): {k: self.read(f"{s}-{k}") for k in keys} for s in self.seeds
                },
            )
            for s in self.seeds:
                self.modelset(s, freeze)
            self.put("freeze", freeze)
            return print(choice)
        freeze = self.read("freeze")
        check(choice == freeze["choice"], "choice drift")
        if mode == "Gallery":
            from iris_gallery import show

            return show(self.path, self.modelset(51, freeze)["384"])
        if mode == "Evaluate":
            for s in self.seeds:
                self.modelset(s, freeze)
            self.put("opening", sha(pack(freeze)))
            p = self.cache("panel", lambda: panel(self.smoke))
            self.cache("overlap", lambda: audit_panel(p))
            for s in self.seeds:

                def evaluate():
                    t = now()
                    models = self.modelset(s, freeze)
                    load_ns = now() - t
                    direct = models.pop("direct")
                    result = run(p, models, direct, choice["robust"], self.smoke)
                    result["load_ns"] = load_ns
                    return result

                self.cache(f"run-{s}", evaluate)
            return
        check(self.read("opening") == sha(pack(freeze)), "opening")
        p = self.read("panel")
        runs = [self.read(f"run-{s}") for s in self.seeds]
        seal = sha(pack([p, runs, freeze]))
        if mode == "Audit":
            from iris_audit import verify_run

            check(
                p == panel(self.smoke) and self.read("overlap") == audit_panel(p),
                "panel drift",
            )
            for s, saved in zip(self.seeds, runs):
                models = self.modelset(s, freeze)
                direct = models.pop("direct")
                rebuilt = run(p, models, direct, choice["robust"], self.smoke)
                check(pack(stable(rebuilt)) == pack(stable(saved)), "replay drift")
                verify_run(p, saved)
            self.put("audit", seal)
            return print("replay and independent checks passed")
        check(mode == "Analyze" and self.read("audit") == seal, "audit missing")
        summary = reduce(runs, choice)
        summary["width_control"] = self.read("scaling")
        summary["catalogue_control"] = extrapolate(
            list(DIMS), [[t[0] for r in runs for t in r["times"][str(k)]] for k in DIMS]
        )
        summary.update(
            load_ns=[r["load_ns"] for r in runs],
            evaluation_ns=[r["elapsed"] for r in runs],
            profile=self.manifest["profile"],
            choice=choice,
            overlap=self.read("overlap"),
            models=freeze["models"],
            energy=None,
        )
        self.put("summary", summary)
        print(summary["profile"], summary["values"], summary["decisions"])


if __name__ == "__main__":
    mode, profile, root = sys.argv[1:]
    Study(profile, root).run(mode)
