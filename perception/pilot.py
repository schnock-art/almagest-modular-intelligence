"""Isolated serial CPU pilot controller. Only generated observations enter these runs."""

import json
import platform
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter_ns as now
import psutil
import numpy as np

from engine import Engine, CORE, QUESTION, ROOT, representation
from sources import cv, frame, values, panel, record, source, Latest, publish
from model import MODEL

sys.path.insert(0, str(ROOT / "experiments"))
from m314_store import BASE, atomic, digest, encode, exclusive, read, save, signature

STAGES = [f"m4.{i}" for i in range(5)] + ["m4.4.1"]


def video_file(folder, a, b, n):
    path = folder / "rehearsal.avi"
    writer = cv.VideoWriter(str(path), cv.VideoWriter_fourcc(*"MJPG"), 30, (800, 400))
    if not writer.isOpened():
        raise IOError("MJPG encoder unavailable")
    try:
        for i in range(n):
            writer.write(panel(a, b if i % 2 == 0 else 15.6))
    finally:
        writer.release()
    return path


def bundles(e, item):
    rgb = dict(
        item.meta,
        clock="sim",
        timestamp_ns=100,
        frame="registered",
        calibration=dict(identity="rig", revision=1, intrinsics="K", extrinsics="T"),
    )
    depth = dict(
        rgb,
        modality="depth",
        stream="depth",
        id="depth/1/0",
        representation="metric.measured.v1",
        format="F32",
        channels="D",
        precision="f32",
        units="m",
        mask="all_valid",
    )

    def check(d):
        return e.rpc(dict(bundle=dict(rgb=rgb, depth=d, max_skew_ns=5)))

    tests = {
        "missing": None,
        "valid": depth,
        "skew": dict(depth, timestamp_ns=106),
        "frame": dict(depth, frame="other"),
        "clock": dict(depth, clock="foreign"),
        "invalid": dict(depth, mask=None),
        "unknown": dict(depth, calibration=None),
        "resolution": dict(depth, size=[640, 480]),
        "estimate": dict(depth, representation="relative.v1"),
        "reconnect": dict(depth, calibration=dict(depth["calibration"], revision=2)),
    }
    return {k: check(v) for k, v in tests.items()}


def contracts(e, a, b, path):
    folder = path / "images"
    folder.mkdir()
    for j in range(4):
        cv.imwrite(str(folder / f"{j}.png"), panel(a, b + j))
    images = list(source(folder))
    single = next(source(folder / "0.png"))
    checks = {
        "file": np.array_equal(single.rgb, images[0].rgb),
        "count": len(images) == 4,
    }
    for i, item in enumerate(images):
        item.meta.update(
            sequence=i + int(i >= 2),
            dropped=int(i == 2),
            timestamp_ns=5000 * i,
            clock="sim",
        )
        record(item, path)
    played = list(source(path / "replay.jsonl"))
    checks["replay"] = len(played) == 4 and all(
        x.meta == y.meta and np.array_equal(x.rgb, y.rgb)
        for x, y in zip(images, played)
    )
    movie = list(source(video_file(path, a, b, 4)))
    checks["movie"] = len(movie) == 4 and all(
        x.meta["size"] == [800, 400] for x in movie
    )
    checks["synthetic"] = next(source("synthetic")).rgb.shape == (400, 800, 3)
    outcomes = bundles(e, single)
    checks["fusion"] = all(
        (v["fusion"] is None) == (k == "valid") and v["rgb"] is None
        for k, v in outcomes.items()
    )
    checks["lost"] = (
        e.join(single, QUESTION, [], stale=True)["refusal"] == "stale_observation"
    )
    checks["readonly"] = not single.rgb.flags.writeable
    return dict(checks=checks, fusion=outcomes)


def reading(r, key):
    return next(
        (v["measure"] for v in r.get("readings", []) if v["instrument"] == key), None
    )


def optics(e, a, b):
    cases = {}
    for i, v in enumerate(
        [
            "base",
            "glare",
            "blur",
            "occlusion",
            "absent",
            "negative",
            "duplex",
            "rotate",
            "perspective",
            "unit",
            "overlap",
            "blank",
        ]
    ):
        item = frame(panel(-a if v == "negative" else a, b, v), seq=i)
        cases[v] = {}
        for module in ["typed", "binary"]:
            r = e.run(item, QUESTION, module)
            m = reading(r, "B")
            exact = (
                m is not None
                and m["value"] == b
                and m["unit"] == ("V" if v == "unit" else "C")
            )
            left = reading(r, "A")
            cases[v][module] = dict(
                exact=exact,
                left=left is not None
                and left["value"] == (-a if v == "negative" else a),
                answer=r["answer"],
                refusal=r["refusal"],
                tokens=[t["text"] for t in r["tokens"]],
                ns=r["elapsed_ns"],
            )
    return cases


def causal(e, a, b):
    cases = {}
    for i, (v, left, right, q, want) in enumerate(
        [
            ("base", a, b, QUESTION, True),
            ("target", a, b, "A above 25 C", False),
            ("threshold", a, b, "B above 45 C", False),
            (
                "equivalent",
                a,
                b,
                "Is the temperature of instrument B above 25 degrees Celsius?",
                True,
            ),
            ("changed", a, 15.6, QUESTION, False),
            ("irrelevant", 12.8, b, QUESTION, True),
            ("missing_image", a, b, QUESTION, None),
            ("missing_text", a, b, "", None),
            ("conflict", a, b, QUESTION, None),
            ("unit", a, b, QUESTION, None),
            ("absent_target", a, b, "D above 25 C", None),
            ("shuffle", b, a, QUESTION, False),
        ]
    ):
        item = frame(
            panel(left, right, v if v in ("unit", "conflict") else "base"), seq=i
        )
        cases[v] = {}
        for arm in [
            "fixed",
            "typed",
            "adaptive",
            "oracle",
            "image",
            "text",
            "constant",
        ]:
            prompt = "" if arm == "image" else q
            if arm == "text" or v == "missing_image":
                r = e.join(item, prompt, [])
            elif arm == "oracle":
                tokens = [
                    dict(
                        source=item.meta["id"],
                        region=[0, j * 200, 800, 200],
                        confidence=100,
                        text=f"{'B' if j or v == 'conflict' else 'A'} {x:.1f} {'V' if j and v == 'unit' else 'C'}",
                    )
                    for j, x in enumerate([left, right])
                ]
                r = e.join(item, prompt, tokens, "oracle")
            elif arm == "constant":
                r = dict(answer=True)
            else:
                r = e.run(item, prompt, "typed" if arm == "image" else arm)
            answer = r["answer"]
            target = (r.get("task") or {}).get("target")
            observed = reading(r, "B")
            sensitive = want is None or (
                target == ("A" if v == "target" else "B")
                and observed is not None
                and observed["value"] == right
            )
            loss = 0 if answer == want else 1 if answer is None else 10
            cases[v][arm] = dict(
                answer=answer,
                loss=loss,
                sensitive=sensitive,
                refusal=r.get("refusal"),
                target=target,
                observed_b=observed,
                observed_a=reading(r, "A"),
                raw=[(t["text"], t["confidence"]) for t in r.get("tokens", [])],
                expected_b=right if want is not None else None,
            )
    return cases


def box_map(box, src, dst):
    return [round(v * dst[j % 2] / src[j % 2]) for j, v in enumerate(box)]


def reuse(e, a, b):
    cases = {}
    for i, v in enumerate(["base", "duplex"]):
        for divisor in [1, 2]:
            image = panel(a, b, v)
            if divisor == 2:
                image = cv.resize(image, (400, 200), interpolation=cv.INTER_AREA)
            item = frame(image, seq=i * 2 + divisor)
            size = item.meta["size"]
            box = [0, size[1] // 2, size[0], size[1] // 2]
            mapped = box_map(box, size, [1000, 1000])
            cell = dict(roundtrip=box_map(mapped, [1000, 1000], size) == box)
            for arm in ["repeated", "shared", "cached", "roi"]:
                if arm == "cached":
                    e.join(item, "A above 25 C", [], reuse=True, plan=True)
                t = now()
                answers = []
                volume = 0
                planning = 0
                cached = 0
                for index, q in enumerate(["A above 25 C", "B above 25 C"]):
                    if index == 0 or arm in ("repeated", "roi"):
                        tokens, stats = e.extract(
                            item, roi=index if arm == "roi" else None
                        )
                        volume += stats["copy_bytes"]
                    r = e.join(item, q, tokens, reuse=arm == "cached")
                    answers.append(r["answer"])
                    planning += r["planning_ns"]
                    cached += int(r["cached"])
                cell[arm] = dict(
                    ns=now() - t,
                    answers=answers,
                    bytes=volume,
                    planning_ns=planning,
                    cached=cached,
                )
            cases[f"{v}-{divisor}"] = cell
    rep = representation()
    bad = [dict(rep, encoder="foreign"), dict(rep, revision="old")]
    ok = e.rpc({"compare": [rep, rep]})["compatible"] and not any(
        e.rpc({"compare": [rep, x]})["compatible"] for x in bad
    )
    return dict(cases=cases, identity=ok)


def schedule(hz):
    queue = Latest()
    served = []
    for i in range(120):
        queue.put(i)
        stride = (2 if i < 60 else 4) if hz == "adaptive" else 30 // hz
        if i % stride == 0:
            served.append(queue.take())
    pending = queue.take()
    if pending is not None:
        served.append(pending)
    return dict(
        served=len(served),
        dropped=queue.dropped,
        ordered=served == sorted(set(served)) and served[-1] == 119,
    )


def continuous(e, a, b, path):
    cases = {str(h): schedule(h) for h in [5, 15, 30, "adaptive"]}
    video = video_file(path, a, b, 12)
    samples = []
    start = now()
    for i, item in enumerate(source(video)):
        r = e.run(item, QUESTION, reuse=True)
        elapsed = r["elapsed_ns"] + item.meta["acquisition_ns"]
        ok = (
            publish(item, r, 1, 1, 0, 500)
            and not publish(item, r, 1, 2, 0, 500)
            and not publish(item, r, 1, 1, 501, 500)
        )
        ok &= not publish(item, dict(r, source="wrong"), 1, 1, 0, 500)
        samples.append(
            dict(
                ok=ok,
                correct=r["answer"] == (i % 2 == 0),
                answer=r["answer"],
                ns=elapsed,
                acquisition_ns=item.meta["acquisition_ns"],
                copy_bytes=r["copy_bytes"],
                **{
                    k: r[k]
                    for k in (
                        "ocr_ns",
                        "planning_ns",
                        "reasoning_ns",
                        "copy_ns",
                        "preprocess_ns",
                        "join_ns",
                    )
                },
            )
        )
    return dict(rates=cases, samples=samples, ns=now() - start)


def trajectory(index, seed):
    a, b = values(seed)
    t = now()
    with tempfile.TemporaryDirectory() as tmp, Engine() as e:
        cold = now() - t
        if index == 5:
            import scenes

            data = scenes.run(e, seed)
        elif index in (0, 4):
            data = (contracts if index == 0 else continuous)(e, a, b, Path(tmp))
        else:
            data = (optics, causal, reuse)[index - 1](e, a, b)
        proc = psutil.Process()
        worker = psutil.Process(e.proc.pid)
        return dict(
            seed=seed,
            data=data,
            cold_ns=cold,
            rss=proc.memory_info().rss,
            core_rss=worker.memory_info().rss,
            peak=getattr(proc.memory_info(), "peak_wset", None),
        )


def verdict(index, items):
    rows = [x["data"] for x in items]
    if index == 5:
        import scenes

        return scenes.decision(rows)
    if index == 0:
        ok = all(all(r["checks"].values()) for r in rows)
        return "accept" if ok else "reject"
    if index == 1:
        if any(
            r["base"]["typed"]["answer"] is False
            or r["blank"]["typed"]["answer"] is not None
            for r in rows
        ):
            return "reject"
        return (
            "accept"
            if all(
                r["base"]["typed"]["exact"] and r["base"]["typed"]["answer"] is True
                for r in rows
            )
            else "inconclusive"
        )
    if index == 2:
        cases = [c for r in rows for c in r.values()]
        if any(
            c["typed"]["loss"] == 10
            or any(c[k]["answer"] is not None for k in ["image", "text"])
            for c in cases
        ):
            return "reject"
        return (
            "accept"
            if all(c["typed"]["loss"] == 0 and c["typed"]["sensitive"] for c in cases)
            else "inconclusive"
        )
    if index == 3:
        cases = [c for r in rows for c in r["cases"].values()]
        if not all(r["identity"] for r in rows) or not all(
            c["roundtrip"] and c["shared"]["answers"] == c["repeated"]["answers"]
            for c in cases
        ):
            return "reject"
        return (
            "accept"
            if sum(c["repeated"]["ns"] - c["shared"]["ns"] for c in cases) > 0
            else "reject"
        )
    ok = all(
        len(r["samples"]) == 12
        and all(x["ok"] for x in r["samples"])
        and all(
            v["ordered"] and v["served"] + v["dropped"] == 120
            for v in r["rates"].values()
        )
        for r in rows
    )
    return "accept" if ok else "reject"


def fingerprint(stage):
    files = [
        "src/main.rs",
        "src/perception.rs",
        "experiments/m314_store.py",
        "docs/m4-methods.md",
        f"docs/{stage}-protocol.md",
        "perception/requirements.txt",
    ]
    files += sorted(
        p.relative_to(ROOT).as_posix() for p in Path(__file__).parent.glob("*.py")
    )
    return dict(
        source=signature(files),
        core=digest(Path(CORE).read_bytes()),
        model=digest(MODEL.read_bytes()),
        python=sys.version,
        platform=platform.platform(),
        opencv=cv.__version__,
        numpy=np.__version__,
        ocr=representation(),
    )


def control(action, stage):
    if action not in ("run", "status", "resume", "report") or stage not in STAGES:
        raise ValueError("Expected run/status/resume/report and m4.0 through m4.4")
    index = STAGES.index(stage)
    home = BASE / stage
    with exclusive(BASE / "benchmark.lock"):
        if action == "run":
            import time

            run = str(time.time_ns())
            meta = fingerprint(stage)
            atomic(home / run / "environment.json", encode(meta))
            atomic(home / "latest", run.encode())
        else:
            run = (home / "latest").read_text()
            if not run.isdecimal():
                raise ValueError("invalid run")
            meta = json.loads((home / run / "environment.json").read_bytes())
            if action != "status" and meta != fingerprint(stage):
                raise ValueError("fingerprint changed, use a new run")
        records = []
        for seed in (
            range(43101, 43106)
            if index == 5
            else range(42001 + 100 * index, 42006 + 100 * index)
        ):
            key = digest(encode([stage, run, meta, seed]))
            path = home / run / f"{seed}.z"
            if not path.exists():
                if action not in ("run", "resume"):
                    continue
                save(path, key, trajectory(index, seed))
            data = read(path, key)
            if data["seed"] != seed:
                raise ValueError("wrong checkpoint")
            records.append(data)
        result = dict(run=run, completed=len(records), total=5)
        if action != "status":
            if len(records) != 5:
                raise ValueError("incomplete pilot")
            result["verdict"] = verdict(index, records)
            atomic(home / run / "report.json", encode(dict(result, records=records)))
        return result


def stable(x):
    if isinstance(x, list):
        return [stable(y) for y in x]
    if isinstance(x, dict):
        return {
            k: stable(v)
            for k, v in x.items()
            if k not in ("ns", "timers")
            and not k.endswith("_ns")
            and k not in ("rss", "core_rss", "peak")
        }
    return x


def verify_all(only=None):
    for index, stage in enumerate(STAGES):
        if only and only != stage:
            continue
        status = control("status", stage)
        folder = BASE / stage / status["run"]
        data = json.loads((folder / "report.json").read_bytes())
        if status["completed"] != 5 or len(data["records"]) != 5:
            raise ValueError("incomplete")
        if fingerprint(stage) != json.loads((folder / "environment.json").read_bytes()):
            raise ValueError("fingerprint mismatch")
        for item in data["records"]:
            output = subprocess.check_output(
                [sys.executable, __file__, str(index), str(item["seed"])]
            )
            if stable(item) != stable(json.loads(output)):
                raise ValueError((stage, item["seed"]))
        print(stage, "verified", flush=True)


if __name__ == "__main__":
    print(json.dumps(trajectory(int(sys.argv[1]), int(sys.argv[2]))))
