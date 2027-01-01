# SPDX-License-Identifier: MPL-2.0
"""Pinned single-writer research runner."""

import io
import json
import os
import platform
import sys
import msvcrt
from pathlib import Path
from time import perf_counter_ns as now

# ruff: noqa: E402
start = now()
for key in ["OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"]:
    os.environ[key] = "1"
import numpy as np
from iris_run import Study, HERE, pack, sha, check
from iris_learn import Model
from wort import train
from wort_diagnostics import lexical, incremental, scaling
from wort_panel import rows
from wort_trial import develop, read_panel, risks, flowers, timing
from wort_audit import review


def previous():
    root = Path(os.environ["LOCALAPPDATA"]) / "Almagest/L5C-1/Study"
    pin = sha(pack(json.loads((root / "manifest").read_bytes())["data"]))

    def read(k):
        x = json.loads((root / k).read_bytes())
        check(x["hash"] == sha(pin.encode() + pack(x["data"])), "old seal")
        return x["data"]

    f = read("freeze")
    check(read("opening") == sha(pack(f)), "old opening")
    return root, f


def stable(v):
    if isinstance(v, list):
        return list(map(stable, v))
    if isinstance(v, dict):
        return {
            k: stable(x)
            for k, x in v.items()
            if k not in ("ns", "update", "validation", "parse")
        }
    return v


class Run(Study):
    def __init__(self, profile, root):
        self.start = start
        self.path = (Path(root) / profile).resolve()
        check(
            all(
                not (p / ".git").exists() and not (p / "opening").exists()
                for p in self.path.parents
            ),
            "isolated root required",
        )
        check(self.path.parent.name.lower().startswith("wort-"), "use Wort- prefix")
        check(not (self.path / ".git").exists(), "checkout")
        check(profile in ("Smoke", "Study"), "profile")
        self.path.mkdir(parents=True, exist_ok=True)
        self.lock = self.file("writer.lock").open("a+b")
        msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
        self.panels = ["Smoke"] if profile == "Smoke" else ["protected", "confirmation"]
        old, f = previous()
        self.models = {}
        weights = {}
        for s in [51] if profile == "Smoke" else [51, 52, 53]:
            data = (old / f"{s}-96.npy").read_bytes()
            check(sha(data) == f["models"][str(s)]["96"]["hash"], "old weights")
            weights[str(s)] = sha(data)
            self.models[s] = Model(np.load(io.BytesIO(data), allow_pickle=False), 96, s)
        files = [
            *HERE.glob("wort*.py"),
            *HERE.glob("iris_*.py"),
            HERE.parent / "docs/wort-protocol.md",
            HERE.parent / "scripts/wort.ps1",
            *[
                HERE / (k + ".py")
                for k in "language b1 a3_external m314_store rose_models rose_history rose_panel l5_audit l5_data l5_model".split()
            ],
        ]
        check(np.__version__ == "2.2.6", "NumPy pin")
        manifest = dict(
            profile=profile,
            weights=weights,
            python=sys.version,
            os=platform.platform(),
            cpu=platform.processor(),
            numpy=np.__version__,
            source={p.name: sha(p.read_bytes()) for p in files},
        )
        self.pin = sha(pack(manifest))
        self.put("manifest", manifest)
        self.startup = now() - start
        print(
            profile,
            "startup ms",
            round((now() - start) / 1e6),
            platform.processor(),
            "plan 10 min, 512 MiB disk, 1 GiB RAM",
        )

    def run(self, mode):
        if mode == "Preflight":
            return
        if mode == "Status":
            return print(sorted(p.name for p in self.path.iterdir()))
        launch = mode in ["Study", "Smoke", "Resume", "Evaluate"]

        def stage(k, make):
            return (
                self.cache(k, make)
                if launch or mode in ["Develop", "Train", "Freeze"]
                else self.read(k)
            )

        dev = stage("development", lambda: develop(self.models.values()))
        diagnostics = stage(
            "diagnostics",
            lambda: dict(
                lexical=lexical(), incremental=incremental(), scaling=scaling()
            ),
        )
        if mode == "Develop":
            return print(dev, "diagnostics saved")
        if mode in ["Audit", "Replay"]:
            check(dev == develop(self.models.values()), "development replay")
        training = stage("training", lambda: train(rows("dev")))
        if mode == "Train":
            return
        if mode in ["Audit", "Replay"]:
            check(training == train(rows("dev")), "training replay")
        freeze = dict(
            diagnostics=sha(pack(diagnostics)),
            selection=dev,
            training=sha(pack(training)),
            pin=self.pin,
        )
        if mode == "Freeze" or launch:
            self.put("freeze", freeze)
        check(self.read("freeze") == freeze, "selection drift")
        if mode == "Freeze":
            return print(dev)
        opening = sha(pack(freeze))
        if launch:
            self.put("opening", opening)
        check(self.read("opening") == opening, "opening")
        for panel in self.panels:

            def record(k, make):
                v = stage(panel + k, make)
                if mode in ["Audit", "Replay"] or launch and mode != "Evaluate":
                    check(pack(stable(v)) == pack(stable(make())), "replay " + k)
                return v

            runs = [
                record(str(s), lambda: read_panel(panel, m, dev, training))
                for s, m in self.models.items()
            ]
            risk = record("risk", lambda: risks(panel))
            flower = record("flowers", lambda: flowers(panel))
            times = [
                stage(panel + "timing" + str(s), lambda: timing(panel, m, dev))
                for s, m in self.models.items()
            ]
            if mode in ["Evaluate", "Replay"]:
                continue
            seal = sha(pack([opening, runs, risk, flower, times]))
            summary = review(panel, runs, dev, risk, flower, times)
            if mode != "Analyze":
                self.put(panel + "audit", seal)
            check(self.read(panel + "audit") == seal, "audit")
            if mode != "Analyze":
                self.put(panel + "summary", summary)
            check(self.read(panel + "summary") == summary, "summary")
            print(panel, dev, summary if mode == "Analyze" else summary["F01_to_F12"])
        import ctypes

        buf = (ctypes.c_size_t * 10)()
        ctypes.windll.kernel32.GetCurrentProcess.restype = ctypes.c_void_p
        if ctypes.windll.psapi.GetProcessMemoryInfo(
            ctypes.c_void_p(ctypes.windll.kernel32.GetCurrentProcess()),
            ctypes.byref(buf),
            ctypes.sizeof(buf),
        ):
            print("peak working set bytes", buf[1])
            if launch and not self.file("resources").exists():
                self.put(
                    "resources",
                    dict(peak=buf[1], elapsed=now() - start, startup=self.startup),
                )
        print(
            "seconds",
            (now() - start) / 1e9,
            "bytes",
            sum(p.stat().st_size for p in self.path.iterdir()),
        )


if __name__ == "__main__":
    mode, profile, root = sys.argv[1:]
    if mode == "Gallery":
        from wort_gallery import show

        show()
    else:
        Run(profile, root).run(mode)
