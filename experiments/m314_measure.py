"""Serial timing phase. The M3.1.3 Rust timing and checksum loop stays frozen."""
from functools import lru_cache
import json
import os
import subprocess
import sys
import time

import numpy as np
import m311_verify_archive as archive
import m312_generator as generator
import m313_pipeline as pipeline
from m314_store import ROOT, digest, encode, signature

EXE = ROOT / "target/release" / ("m313-bench.exe" if os.name == "nt" else "m313-bench")
REPS = 10000
FIELDS = "condition artifact sha256 family objective seed shuffled".split()


def fingerprints():
    files = signature([
        "experiments/m314_measure.py", "experiments/m311_verify_archive.py",
        "experiments/m312_generator.py", "experiments/m313_pipeline.py",
        "docs/m3.1.1-wraparound-protocol.md", "Cargo.lock", "Cargo.toml", "build.rs",
        *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "src").glob("*.rs")
                if p.name != "main.rs"), "src/bin/m313-bench.rs",
    ])
    return dict(files=files, executable=digest(EXE.read_bytes()), python=sys.version,
                numpy=np.__version__, namespace=generator.TEST_NAMESPACE)


@lru_cache(maxsize=1)
def design():
    return [generator.generate_test_group(i) for i in range(544)]


@lru_cache(maxsize=2)
def observations(radius):
    pairs = [(g, v) for g in design() for v in g["variants"] if v["radius_mode"] == radius]
    if len(pairs) != 2176:
        raise ValueError("incomplete design")
    scenes = [dict(scene=v["scene"], truth=v["label"], stratum=g["stratum"]) for g,v in pairs]
    return pairs, scenes


def measure(item):
    start = time.perf_counter()
    model = archive.load_bound_model(archive.DEFAULT_ARCHIVE, item)
    loaded = time.perf_counter()
    transform, radius, mode = item["condition"].split("__")
    pairs, scenes = observations(radius)
    request = dict(model_json=encode(model).decode(), calibration=item["calibration_max_per_pointer_deg"],
                   min=item["training_norm_min"], max=item["training_norm_max"],
                   mode=mode, transform=transform, radius=radius)

    def invoke(batch):
        proc = subprocess.run([str(EXE)], input=encode(dict(request, scenes=batch)),
                              stdout=subprocess.PIPE, timeout=120, check=True)
        out = json.loads(proc.stdout)
        if (out["schema"] != "ami.m313.test-evaluation.v1" or out["samples"] != 31
                or len(out["rows"]) != len(batch) or len(out["timing"]) != 6
                or any(len(x["samples_ns"]) != 31 for x in out["timing"].values())):
            raise ValueError("incomplete benchmark")
        return out

    bench = invoke(scenes)
    rows = []
    for rust, (group, variant) in zip(bench["rows"], pairs, strict=True):
        scene = variant["scene"]
        if (rust["group_id"], rust["variant"]) != (scene["group_id"], scene["variant"]):
            raise ValueError("observation ordering mismatch")
        rows.append(dict(group_id=group["group_id"], stratum=group["stratum"],
                         variant=scene["variant"], truth=variant["label"],
                         exact_separation=group["exact_separation"], resolution=scene["resolution_px"],
                         noise=scene["noise_bound_per_axis_px"], grid=scene["quantization_px"],
                         calibration_deg=request["calibration"], rust=rust))

    timed = {}
    for name, predicate in pipeline.slice_predicates().items():
        if mode == "continuous" and name.startswith("quantization_"):
            continue
        ids = [i for i, row in enumerate(rows) if not pairs[i][0]["panel"] and predicate(row)]
        if len({rows[i]["group_id"] for i in ids}) < 5:
            continue
        result = invoke([scenes[i] for i in ids])
        timed[name] = result["timing"]
    record = {field: item[field] for field in FIELDS}
    for field in ("timing", "model_loading_ns", "preparation_ns"):
        record[field] = bench[field]
    return dict(record=record, rows=rows, slices=timed,
                verified_loading_seconds=loaded-start, measurement_seconds=time.perf_counter()-start)
