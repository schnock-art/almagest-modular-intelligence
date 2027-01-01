# SPDX-License-Identifier: MPL-2.0
"""L5B.1 Windows operator. Never writes to the L5/1 store."""

# ruff: noqa: E402
import os

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"
import io
import json
import msvcrt
import platform
import shutil
import sys
from pathlib import Path
from time import perf_counter_ns as now
import numpy as np
import l5_data as old
import rose_garden as garden
from rose_history import History, review, pack, sha, check, HERE, SEEDS
from rose_panel import training, panel, verify, overlap
from rose_models import develop, compact, occupancy
from rose_score import regression, retro_report, examine, report, timing

ARMS = "full short repeat aug flat slots cross bins".split()


def stable(rows):
    return [
        {k: v for k, v in r.items() if not k.endswith(("_ns", "_time")) and k != "ns"}
        for r in rows
    ]


class Study:
    def __init__(self, profile, root, history):
        self.smoke = profile == "Smoke"
        self.seeds = (41,) if self.smoke else (41, 42, 43)
        self.blocks, self.short, self.epochs = (
            (8, 96, 2) if self.smoke else (96, 576, 4)
        )
        self.kind = "mock" if self.smoke else "final"
        self.path = (Path(root) / profile).resolve()
        hist = Path(history).resolve()
        check(
            not self.path.is_relative_to(hist)
            and not hist.is_relative_to(self.path)
            and not any((x / ".git").exists() for x in (self.path, *self.path.parents)),
            "separate private root required",
        )
        self.history = {p: History(hist, p) for p in ("Standard", "Comprehensive")}
        self.path.mkdir(parents=True, exist_ok=True)
        self.lock = (self.path / "writer.lock").open("a+b")
        msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
        files = [
            *HERE.glob("rose_*.py"),
            HERE / "l5_audit.py",
            HERE.parent / "scripts/rose.ps1",
            HERE.parent / "docs/rose-protocol.md",
        ]
        manifest = dict(
            profile=profile,
            blocks=self.blocks,
            epochs=self.epochs,
            seeds=list(self.seeds),
            short=self.short,
            history={p: [h.pin, h.frozen] for p, h in self.history.items()},
            source={x.name: sha(x.read_bytes()) for x in files},
            python=sys.version,
            numpy=np.__version__,
            cpu=platform.processor(),
            os=platform.platform(),
            threads=1,
            gpu=0,
            rights="original synthetic local only",
        )
        self.pin = sha(pack(manifest))
        self.put("manifest", manifest)

    def exists(self, k):
        return (self.path / k).is_file()

    def save(self, k, data):
        p = self.path / k
        if p.exists():
            check(p.read_bytes() == data, "changed " + k)
        else:
            tmp = p.with_name(k + ".partial")
            tmp.write_bytes(data)
            tmp.replace(p)

    def put(self, k, x):
        self.save(k, pack(dict(data=x, hash=sha(self.pin.encode() + pack(x)))))
        return x

    def get(self, k):
        obj = json.loads((self.path / k).read_bytes())
        check(obj["hash"] == sha(self.pin.encode() + pack(obj["data"])), "seal " + k)
        return obj["data"]

    def cached(self, k, fn):
        if self.exists(k):
            return self.get(k)
        t = now()
        result = fn()
        print(k, round((now() - t) / 1e9, 3), "seconds", flush=True)
        return self.put(k, result)

    def data(self):
        t = now()
        train = list(training(self.blocks))
        dev = list(panel("dev"))
        return dict(train=train, dev=dev, ns=now() - t)

    def fit_one(self, seed, arm, data):
        def fit():
            weights, metrics = develop(
                data["train"], data["dev"], seed, self.epochs, self.short, [arm]
            )
            w = weights[arm]
            dense, small = compact(w)
            self.save(f"{seed}-{arm}.npy", dense)
            self.save(f"{seed}-{arm}.compact", small)
            return dict(
                **metrics[arm],
                dense=len(dense),
                compact=len(small),
                hash=sha(dense),
                packed=sha(small),
            )

        key = f"{seed}-{arm}"
        meta = self.cached(key, fit)
        self.weights(key, meta)
        return meta

    def weights(self, k, meta):
        data = (self.path / (k + ".npy")).read_bytes()
        check(
            sha(data) == meta["hash"]
            and sha((self.path / (k + ".compact")).read_bytes()) == meta["packed"],
            "weight drift",
        )
        return np.load(io.BytesIO(data), allow_pickle=False)

    def retro(self, audit=False):
        records = list(old.rows("fresh", 8)) + list(old.rows("held", 8))
        if self.smoke:
            records = records[:24] + records[192:216]
        runs = {}
        for p, h in self.history.items():
            runs[p] = []
            for s in SEEDS[: len(self.seeds)]:
                weights = {a: h.load(s, a) for a in ["typed", "direct"]}
                k = f"retro-{p}-{s}"
                if audit:
                    saved = self.get(k)
                    check(
                        stable(saved) == stable(regression(records, weights)),
                        "regression drift",
                    )
                else:
                    saved = self.cached(k, lambda: regression(records, weights))
                if p == "Standard":
                    original = {r["key"]: r for r in h.read(f"run-{s}")}
                    for r in saved:
                        v = original[r["key"]]
                        check(
                            r["typed"] == [v["typed"]["pred"], v["typed"]["other"]]
                            and r["direct"]
                            == [v["direct"]["answer"], v["direct"]["other"]],
                            "Standard replay",
                        )
                runs[p].append(saved)
        result = retro_report(records, runs)
        if audit:
            check(self.get("regression") == result, "regression summary")
        else:
            self.put("regression", result)
        return result

    def run(self, mode):
        if mode == "Status":
            return print(sorted(x.name for x in self.path.iterdir()))
        if mode == "Preflight":
            check(shutil.disk_usage(self.path).free >= 512 * 2**20, "reserve 512 MiB")
            return print("verified historical inputs", self.kind, self.pin)
        if mode == "Gallery":
            return garden.gallery(self.path)
        if mode == "Smoke":
            check(self.smoke, "Smoke profile only")
        if mode in ("Smoke", "Resume"):
            for step in "Preflight Regression Generate Verify Develop Screen Train Evaluate Audit Analyze".split():
                self.run(step)
            return
        if mode == "Regression":
            self.retro()
            return print(self.retro(True))
        if mode == "Generate":
            self.cached("dataset", self.data)
            return
        data = self.get("dataset")
        if mode == "Verify":

            def validation():
                t = now()
                check(
                    data["train"] == list(training(self.blocks))
                    and data["dev"] == list(panel("dev")),
                    "regeneration",
                )
                verify(data["train"] + data["dev"])
                return dict(
                    hash=sha(pack(data)),
                    activity=occupancy(data["train"]),
                    ns=now() - t,
                )

            self.cached("verified", validation)
            return
        verified = self.get("verified")
        check(verified["hash"] == sha(pack(data)), "data changed")
        if mode in ("Develop", "Screen", "Train"):
            arms = ["cross", "bins"] if mode == "Develop" else ARMS
            fits = {
                f"{s}-{a}": self.fit_one(s, a, data) for s in self.seeds for a in arms
            }
            if mode == "Develop":
                return
            scores = {
                a: sum(fits[f"{s}-{a}"]["dev"] for s in self.seeds) / len(self.seeds)
                for a in ("cross", "bins")
            }
            choice = max(scores, key=scores.get)
            self.put("screen", dict(choice=choice, scores=scores))
            print("development", choice, scores)
            if mode == "Train":
                self.put("frozen", fits)
            return
        fits = self.get("frozen")
        choice = self.get("screen")["choice"]
        if mode == "Analyze":
            runs = [self.get(f"pred-{s}") for s in self.seeds]
            rows = self.get("panel")
            pairs = self.get("pairs")
            reg = self.get("regression")
            check(
                self.get("audit") == sha(pack([runs, rows, pairs, reg, fits, choice])),
                "stale audit",
            )
            support = {r["y"] for r in data["train"]}
            result = report(rows, runs, choice, support)
            g = garden.summarize(pairs)
            effects = result["effects"]
            values = {k: v["value"] for k, v in effects.items() if k.startswith("F")}
            mat = g["integrated"]["clarify"]
            eq = g["integrated"]["preview"]
            full = [fits[f"{s}-full"] for s in self.seeds]
            values.update(
                F01=reg["Comprehensive_held"]["rates"][0],
                F06=100 * mat["clarify"] / sum(mat.values()),
                F07=100
                * (g["nearest"]["clarify"]["preview"] - mat["preview"])
                / sum(mat.values()),
                F08=100 * eq["preview"] / sum(eq.values()),
                F11=100
                * (1 - sum(x["compact"] for x in full) / sum(x["dense"] for x in full)),
                F12=result["F12"],
            )
            decisions = [
                effects["volume"]["value"] >= 5,
                values["F04"] >= 5 and values["F05"] <= 2,
                values["F07"] >= 20
                and values["F06"] == 100
                and values["F08"] >= 90
                and not g["integrated"]["abstain"]["preview"],
                values.get("F09", -101) >= 5,
                values["F10"] >= 5,
            ]
            summary = dict(
                kind=self.kind,
                forecast=values,
                decisions=decisions,
                comparison=choice,
                regression=reg,
                garden=g,
                garden_timing={
                    k: timing([p[k] for p in pairs]) for k in ("candidate_ns", "ns")
                },
                garden_capture=[
                    sum(p["recovered"] for p in pairs if p["expected"] != "abstain"),
                    sum(p["expected"] != "abstain" for p in pairs),
                ],
                capacity={
                    k: {
                        field: v[field]
                        for field in (
                            "allocated",
                            "nonzero",
                            "bytes",
                            "dense",
                            "compact",
                            "dev",
                            "ns",
                        )
                    }
                    for k, v in fits.items()
                },
                activity={
                    k: v for k, v in verified["activity"].items() if k != "per_epoch"
                },
                training_ns=sum(x["ns"] for x in fits.values()),
                generation_ns=data["ns"],
                verification_ns=verified["ns"],
                energy=None,
                **result,
            )
            self.put("summary", summary)
            return print(self.kind, values, decisions)
        check(mode in ("Evaluate", "Audit"), "mode")
        audit = mode == "Audit"
        self.get("regression")
        for k, m in fits.items():
            self.weights(k, m)
        opening = dict(kind=self.kind, freeze=sha(pack([fits, choice])))
        if audit:
            check(self.get("opening") == opening, "opening drift")
            self.retro(True)
            rows = self.get("panel")
            check(rows == list(panel(self.kind)), "panel drift")
        else:
            self.put("opening", opening)
            rows = self.cached("panel", lambda: list(panel(self.kind)))
        verify(rows)
        if not self.smoke:
            stats = overlap(rows)
            if audit:
                check(self.get("overlap") == stats, "overlap")
            else:
                self.put("overlap", stats)
        runs = []
        for s in self.seeds:
            models = {a: self.weights(f"{s}-{a}", fits[f"{s}-{a}"]) for a in ARMS}
            for p, h in self.history.items():
                models[p.lower()] = h.load(s - 10, "typed")
            for a in ("small", "wide"):
                models[a] = self.history["Comprehensive"].load(s - 10, a)
            examine(rows[:1], models)
            key = f"pred-{s}"
            if audit:
                saved = self.get(key)
                check(
                    stable(saved) == stable(examine(rows, models)), "prediction drift"
                )
                runs.append(saved)
            else:
                self.cached(key, lambda: examine(rows, models))
        if audit:
            pairs = self.get("pairs")
            check(stable(pairs) == stable(garden.evaluate(self.smoke)), "garden drift")
            self.put(
                "audit",
                sha(pack([runs, rows, pairs, self.get("regression"), fits, choice])),
            )
            print("verified replay")
        else:
            self.cached("pairs", lambda: garden.evaluate(self.smoke))


if __name__ == "__main__":
    mode, profile, root, history = sys.argv[1:]
    if mode == "Review":
        print(review(History(history, "Standard")))
    else:
        Study(profile, root, history).run(mode)
