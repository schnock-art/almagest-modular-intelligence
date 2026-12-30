# SPDX-License-Identifier: MPL-2.0
"""Local research engine. No runtime access on offline replay."""

import json, os, time
from pathlib import Path
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    m: r["meta"]
    for m, r in zip(
        ("small", "large"), json.loads((ROOT / "docs/l4d-pilot.json").read_bytes())[1:]
    )
}


def library(path=None):
    p = (
        Path(
            path
            or os.getenv("AMI_BENCH_ROOT")
            or Path(os.getenv("LOCALAPPDATA", Path.home())) / "Almagest" / "B2"
        )
        .expanduser()
        .resolve()
    )
    if (
        p == ROOT
        or ROOT in p.parents
        or any((d / ".git").exists() for d in (p, *p.parents))
    ):
        raise ValueError("use an external library")
    p.mkdir(exist_ok=True, parents=True)
    return p


def intention(i):
    return ["add", "multiply"][i % 2], 11 + i % 83, 101 + i // 83


def wording(i, k, style="typed"):
    op, x, y = intention(i)
    desc = {
        "typed": "Use varied grammatical constructions.",
        "chat": "Use informal dialogue with a correction or typo.",
        "scene": "Invent short real world stories.",
        "free": "Use informal English.",
    }[style]
    prompt = f"Write {k} distinct English questions asking a student to {op} {x} and {y}. {desc} Include both digits exactly once per question, no answers. "
    if style == "free":
        return prompt + "Return one line per question.", None
    return prompt + "Return only a JSON array of strings.", dict(
        type="array", minItems=k, maxItems=k, items={"type": "string"}
    )


def spec(model, prompt, schema, seed, draw, author=False):
    meta = PINS[model]
    return dict(
        model=model,
        digest=meta["model"]["digest"],
        runtime=meta["version"],
        quant="Q4_K_M",
        tokenizer_and_template=meta["model"]["digest"],
        backend="CUDA-5080/616.87",
        system="embedded",
        tools=[],
        prompt=prompt,
        schema=schema,
        seed=seed,
        draw=draw,
        temperature=0.75 if author else 0,
        limit=(96 if schema is None or schema.get("maxItems") == 1 else 256)
        if author
        else 16,
        threads=8,
        context=4096,
        batch=512,
        gpu=99,
        adapter=1,
    )


class RepeatAbort(RuntimeError):
    """A completed model attempt without a usable answer."""

    def __init__(self, record):
        super().__init__("token repeat limit")
        self.record = dict(record, done_reason="repeat_limit", response=None)


def checked_result(r, digest):
    if r["model"] != digest or not r["vram"]:
        raise RuntimeError("placement")
    if r.get("error") == "prediction aborted, token repeat limit reached":
        raise RepeatAbort(r)
    if r.get("error"):
        raise RuntimeError("inference")
    return r


@contextmanager
def worker(path, model):
    from e42_local import server, inventory, Meter, payload

    import subprocess

    if (
        subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
            text=True,
        ).strip()
        != "NVIDIA GeForce RTX 5080 Laptop GPU, 616.87"
    ):
        raise RuntimeError("placement pin")
    pin = PINS[model]
    tag = pin["tag"]
    with server("gpu", path / f"server-{time.time_ns()}.log") as owner:
        info = inventory()
        m = info["models"][tag]
        if (
            info["version"] != pin["version"]
            or m["digest"] != pin["model"]["digest"]
            or m["licence"] != "Apache License"
        ):
            raise RuntimeError("pin")
        meter = Meter()

        def infer(s):
            if s != spec(
                model,
                s["prompt"],
                s["schema"],
                s["seed"],
                s["draw"],
                bool(s["temperature"]),
            ):
                raise ValueError("configuration")
            body = payload(
                tag, "gpu", s["prompt"], s["limit"], fmt=s["schema"], threads=8
            )
            body["options"].update(seed=s["seed"], temperature=s["temperature"])
            r = meter.infer(owner, body)
            return checked_result(r, m["digest"])

        try:
            yield infer
        finally:
            meter.close()


if __name__ == "__main__":
    p = library() / "pilot"
    for m in PINS:
        with worker(p, m) as call:
            for i in range(8):
                k = 1 if i % 4 < 2 else 4
                req = spec(m, *wording(i, k), 900 + i, 0, True)
                file = p / f"{m}-{i}.json"
                if file.exists():
                    continue
                r = call(req)
                with file.open("x") as f:
                    json.dump([req, r], f)
                print(
                    m,
                    i,
                    k,
                    round(r["ns"] / 1e6),
                    r["done_reason"],
                    len(json.loads(r["response"])) if r["done_reason"] == "stop" else 0,
                )
