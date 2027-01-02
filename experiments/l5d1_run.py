# SPDX-License-Identifier: MPL-2.0
import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import shutil
import hashlib
import json
import sys
import time
import platform
import statistics as st
import io
import msvcrt
from pathlib import Path
import numpy as np
from l5d1_audit import verify
from l5d1 import fit, SIMPLE, BUDGETS
from l5d1_panel import DIRECT, direct_rows, training, probe, talk, SEEDS, WIDTHS, DET

SIZES = dict(Smoke=4, Standard=64, Comprehensive=1280, Extended=2560)


def digest(b):
    return hashlib.sha256(b).hexdigest()


def encode(x):
    return json.dumps(x, sort_keys=True, allow_nan=False).encode()


def save(p, b):
    if p.exists():
        if p.read_bytes() != b:
            raise ValueError(f"conflict {p}")
        return
    temp = p.with_suffix(".part")
    temp.write_bytes(b)
    temp.rename(p)


def seal(p, x):
    save(p, encode([digest(encode(x)), x]))


def read(p):
    h, x = json.loads(p.read_bytes())
    if h != digest(encode(x)):
        raise ValueError(p)
    return x


def inventory():
    base = Path(os.environ["LOCALAPPDATA"]) / "Almagest"
    return {
        s: ("present" if (base / s).exists() else "missing") + " / hold"
        for s in [
            "ExternalLanguage/" + x for x in ("tm1", "tm4", "massive", "sgd", "gsm8k")
        ]
        + ["B2/library.sqlite3", "AMIxandria/B21"]
    }


def manifest(profile):
    files = (
        list(Path("experiments").glob("l5d1*.py"))
        + [Path("experiments") / s for s in ("l5d.py", "lg4.py", "i66_search.py")]
        + [Path("docs/l5d1-protocol.md")]
    )
    return dict(
        profile=profile,
        python=sys.version,
        numpy=np.__version__,
        cpu=platform.processor(),
        files={p.name: digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in files},
    )


def train(root, create):
    models = {}
    for name, width, n, div in [(str(w), w, 512, True) for w in WIDTHS] + [
        ("direct", 20000, 512, True),
        ("low", 10000, 128, True),
        ("narrow", 10000, 512, False),
    ]:
        models[name] = []
        for seed in SEEDS:
            p = root / f"{name}-{seed}.npy"
            if create and not p.exists():
                t = time.perf_counter()
                rows = list(training(seed, n, div))
                w = (
                    fit(list(direct_rows(rows)), width, seed, DIRECT)
                    if name == "direct"
                    else fit(rows, width, seed)
                )
                buf = io.BytesIO()
                np.save(buf, w)
                save(p, buf.getvalue())
                print(name, seed, round(time.perf_counter() - t, 3), "s", flush=True)
            models[name].append(np.load(p, allow_pickle=False))
    return models


def selection(models):
    rows = [
        probe("validation" + str(i), models) | talk("validation" + str(i))
        for i in range(32)
    ]
    av = {k: st.mean(x[k] for x in rows) for k in rows[0] if not k.endswith("ns")}
    return dict(
        reader=max(map(str, WIDTHS), key=lambda a: av[a + ".service"]),
        simple=max(SIMPLE, key=av.get),
        context=max(DET[:2] + ("retrieval",), key=av.get),
        det=max(DET + ("retrieval",), key=av.get),
        validation=av,
    )


def audit(x):
    for m in SIMPLE + ("budget", "short", "dp", "never"):
        for k in BUDGETS:
            p = f"{m}.{k}."
            n = x[p + "questions"]
            if not (
                0 <= n <= k
                and n <= x[p + "cost"] <= 2 * n
                and 1 <= x[p + "remaining"] <= 10
                and x[p + "wrong"] + x[p + "exact"] == int(x[p + "remaining"] == 1)
            ):
                raise ValueError(p)
            if (x["withdraw"] or m == "never") and n:
                raise ValueError("stop")
            if x["absent"] and x[p + "exact"]:
                raise ValueError("absent")
        if x[m] != st.mean(x[f"{m}.{k}.exact"] for k in BUDGETS):
            raise ValueError(m)
    if x["F07"] != x["budget.1.exact"] - x["split.1.exact"]:
        raise ValueError("F07")
    for w in WIDTHS:
        a = [x[f"{w}.recall{k}"] for k in (1, 2, 4, 8)]
        if sorted(a) != a or not 0 <= min(a) <= max(a) <= 1:
            raise ValueError(w)


def summary(rows):
    def interval(arr):
        m = st.mean(arr)
        e = 3.2 * st.stdev(arr) / len(arr) ** 0.5
        return [m, m - e, m + e]

    out = {k: interval([x[k] for x in rows]) for k in rows[0]}
    eligible = [x["dp"] for x in rows if x["eligible_dp"]]
    out["dp_complete_clean"] = interval(eligible) if len(eligible) > 1 else None
    if out["clean_loss"][0] > 0.02:
        out["F05"] = None
    for k in ("F02", "F09", "F11", "F12", "energy", "peak_memory"):
        out[k] = None
    return out


def run(root, mode, profile):
    start = time.perf_counter()
    stamp = manifest(profile)
    print(profile, mode, SIZES[profile], "blocks per panel", flush=True)
    if mode == "Preflight":
        free = shutil.disk_usage(root).free
        print("Free MiB", free // 2**20, "reserve 512 MiB")
        if free < 512 * 2**20:
            raise OSError("Insufficient space")
        if (root / "manifest.json").exists() and read(root / "manifest.json") != stamp:
            raise ValueError("changed runtime")
    if mode in ("Inventory", "Challenges", "Preflight"):
        print(inventory(), "Internal only. Independent arms held.")
        if mode == "Challenges":
            print(
                Path("docs/l5d1-protocol.md")
                .read_text(encoding="utf8")
                .split("Blind brief")[1]
                .split("##")[0]
            )
        return
    seal(root / "manifest.json", stamp)
    auto = mode == "Resume"
    if auto or mode == "Develop":
        seal(
            root / "development.json",
            {
                k: v
                for k, v in (probe("development", {}) | talk("development")).items()
                if not k.endswith("ns")
            },
        )
        if not auto:
            return
    models = train(root, auto or mode == "Train")
    if mode == "Train":
        return
    p = root / "selection.json"
    if mode == "Select" or (auto and not p.exists()):
        seal(p, selection(models))
    choices = read(p)
    print({k: v for k, v in choices.items() if k != "validation"})
    if mode == "Select":
        return
    lock = dict(
        stamp=stamp,
        choices=choices,
        weights={p.name: digest(p.read_bytes()) for p in root.glob("*.npy")},
    )
    p = root / "lock.json"
    if auto or mode == "Lock":
        if not p.exists() and choices != selection(models):
            raise ValueError("selection")
        seal(p, lock)
    if read(p) != lock:
        raise ValueError("source or weights changed")
    if mode == "Lock":
        return
    for panel in ("Primary", "Confirmation"):
        if mode in ("Primary", "Confirmation") and mode != panel:
            continue
        rows = []
        for i in range(SIZES[profile]):
            key = (
                ("development/" if profile == "Smoke" else "041/")
                + profile
                + "/"
                + panel
                + "/"
                + str(i)
            )
            p = root / f"{panel}-{i}.json"
            if not p.exists() and (auto or mode == panel):
                x = probe(key, models) | talk(key)
                x["F08"] = x["budget"] - x[choices["simple"]]
                x["H1"] = x["typed"] - x[choices["context"]]
                x["hybrid"] = x[choices["reader"] + ".service"]
                audit(x)
                seal(p, [digest(encode(lock)), key, x])
            h, id_, x = read(p)
            if h != digest(encode(lock)) or id_ != key:
                raise ValueError(p)
            audit(x)
            if x["F08"] != x["budget"] - x[choices["simple"]]:
                raise ValueError("F08")
            verify(x, choices)
            rows.append(x)
            if (i + 1) % 64 == 0:
                print(
                    panel, i + 1, round(time.perf_counter() - start, 1), "s", flush=True
                )
        out = summary(rows)
        if mode != "Audit":
            seal(root / (panel + "-summary.json"), out)
        elif out != read(root / (panel + "-summary.json")):
            raise ValueError(panel)
        print(
            panel,
            {
                k: round(v[0], 4) if v else None
                for k, v in out.items()
                if k.startswith("F") or k in ("H1", "hybrid")
            },
        )
    print(
        round(time.perf_counter() - start, 2),
        "seconds",
        sum(p.stat().st_size for p in root.iterdir()),
        "bytes",
    )


if __name__ == "__main__":
    mode, profile = sys.argv[1:]
    if (
        mode
        not in "Inventory Challenges Preflight Develop Train Select Lock Primary Confirmation Audit Analyze Resume".split()
    ):
        raise ValueError(mode)
    if profile not in SIZES:
        raise ValueError(profile)
    root = Path(os.environ["LOCALAPPDATA"]) / "Almagest" / "L5D1-v1" / profile
    root.mkdir(exist_ok=True, parents=True)
    with (root / "run.lock").open("a+b") as f:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        run(root, mode, profile)
