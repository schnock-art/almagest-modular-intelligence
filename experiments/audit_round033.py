# SPDX-License-Identifier: MPL-2.0
"""Read-only point reduction from the original Study. No training or opening."""

import hashlib
import json
import os
from collections import Counter
from pathlib import Path
from statistics import median
from math import isclose


def digest(value):
    return hashlib.sha256(value).hexdigest()


def encode(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def require(ok, key):
    if not ok:
        raise ValueError(key)


def reduce(root):
    pin = digest(encode(json.loads((root / "manifest").read_bytes())["data"]))

    def read(key):
        obj = json.loads((root / key).read_bytes())
        require(digest(pin.encode() + encode(obj["data"])) == obj["hash"], key)
        return obj["data"]

    require(read("manifest")["profile"] == "Study", "profile")
    seeds = [41, 42, 43]
    runs = [read(f"pred-{s}") for s in seeds]
    panel, pairs, reg, fits, choice = [
        read(k) for k in ("panel", "pairs", "regression", "frozen", "screen")
    ]
    choice = choice["choice"]
    require(
        read("opening") == dict(kind="final", freeze=digest(encode([fits, choice]))),
        "opening",
    )
    require(
        read("audit") == digest(encode([runs, panel, pairs, reg, fits, choice])),
        "audit",
    )
    support = {r["y"] for r in read("dataset")["train"]}
    n = Counter()
    times = {"small": [], "wide": []}
    for s, run in zip(seeds, runs, strict=True):
        for x in read(f"retro-Comprehensive-{s - 10}"):
            _, _, part, _, idx = x["key"].split("/")
            if part == "held":
                n["retro"] += 1
                n["old"] += x["typed"][0] == int(idx)
        for r, x in zip(panel, run, strict=True):
            require(r["key"] == x["key"], "identity")
            obs = r["doc"]["objects"]
            if len(obs) != 8:
                continue
            i = r["i"]
            n["n"] += 1
            for a in ("standard", "comprehensive", "full", "aug", "short", "repeat"):
                n[a] += x[a][0] == i
            for a in times:
                times[a].append(sum(x[a + "_time"]))
            for a in ("full_noise", "aug_noise"):
                n[a] += x[a] == i
            if i in (0, 7, 9, 14, 18, 21):
                n["held"] += 1
                for a in ("flat", "slots"):
                    n[a] += x[a][0] == i
            if r["f"] == 10:
                n["inverse"] += 1
                n["wrong_side"] += bool((x["comprehensive"][0] ^ i) & 2)
            if i < 8:
                (anchor,) = [
                    o["x"] for o in obs if o["color"] == ("green", "yellow")[i % 2]
                ]
                xs = [o["x"] for o in obs if o["color"] == ("red", "blue")[i // 4]]
                y = [str(sum(t < anchor for t in xs)), str(sum(t > anchor for t in xs))]
                if i & 2:
                    y.reverse()
                if set(y) <= support:
                    n["counts"] += 1
                    n["direct"] += x[choice] == y
                    n["typed"] += x["full"] == [i, i] and x["answers"] == y
    for p in pairs:
        group = p["expected"]
        n[group] += 1
        for a, d in p["controls"].items():
            n[a + "_" + group + "_" + d] += 1
    for s in seeds:
        for extension in ("compact", "npy"):
            b = (root / f"{s}-full.{extension}").read_bytes()
            require(
                digest(b)
                == fits[f"{s}-full"]["packed" if extension == "compact" else "hash"],
                "weight",
            )
            n[extension] += len(b)
    values = [100 * n["old"] / n["retro"], 100 * n["comprehensive"] / n["n"]]
    for a, b, k in [
        ("comprehensive", "standard", "n"),
        ("aug_noise", "full_noise", "n"),
        ("full", "aug", "n"),
        ("integrated_clarify_clarify", "zero", "clarify"),
        ("nearest_clarify_preview", "integrated_clarify_preview", "clarify"),
        ("integrated_preview_preview", "zero", "preview"),
        ("typed", "direct", "counts"),
        ("slots", "flat", "held"),
        ("npy", "compact", "npy"),
    ]:
        values.append(100 * (n[a] - n[b]) / n[k])
    values.append(median(times["wide"]) / median(times["small"]))
    summary = read("summary")
    for j, v in enumerate(values, 1):
        key = f"F{j:02}"
        require(isclose(v, summary["forecast"][key], abs_tol=1e-10), key)
    for arm, key in [("short", "volume"), ("repeat", "diversity")]:
        require(
            isclose(
                100 * (n["full"] - n[arm]) / n["n"], summary["effects"][key]["value"]
            ),
            key,
        )
    print("Verified all 12 endpoints", values)
    print({k: v for k, v in n.items() if k.count("_") < 2})


if __name__ == "__main__":
    reduce(Path(os.environ["LOCALAPPDATA"]) / "Almagest/L5B1-1/Study")
