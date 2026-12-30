# SPDX-License-Identifier: MPL-2.0
"""Only the installed E4.2 models, isolated private local server."""

import json
from contextlib import contextmanager
from e42_local import server, inventory, Meter, payload, BASE, ROOT, Q

SMALL = "qwen2.5-coder:0.5b"
DIR = BASE / "ld"


@contextmanager
def engine(tag, mode, folder):
    with server(mode, folder / "server.log") as owner:
        info = inventory()
        pin = json.loads((ROOT / "docs/e42-models.json").read_bytes())["models"][tag]
        actual = info["models"][tag]
        if actual["digest"] != pin["digest"] or actual["licence"] != "Apache License":
            raise ValueError("model pin")
        meter = Meter()

        def call(prompt, schema=None, limit=32):
            r = meter.infer(
                owner, payload(tag, mode, prompt, limit, fmt=schema, threads=8)
            )
            if (
                r["model"] != actual["digest"]
                or (mode == "cpu" and r["vram"] != 0)
                or (mode == "gpu" and not r["vram"])
            ):
                raise RuntimeError("placement")
            return r

        try:
            yield call, dict(tag=tag, mode=mode, version=info["version"], model=actual)
        finally:
            meter.close()


def pilot():
    results = []
    for tag, mode in [(SMALL, "cpu"), (SMALL, "gpu"), (Q, "gpu")]:
        with engine(tag, mode, DIR / "pilot" / (mode + tag.split(":")[1])) as (
            call,
            meta,
        ):
            runs = []
            for j in range(6):
                r = call(
                    f"Given X={42 + j}, Y=3, classify 'combine X and Y'. Choose operation codes in decreasing plausibility: A add, B subtract, C multiply, D divide. Return four codes.",
                    dict(
                        type="array",
                        items=dict(type="string", enum=list("ABCD")),
                        minItems=4,
                        maxItems=4,
                    ),
                )
                runs.append(
                    [
                        r[k]
                        for k in (
                            "ns",
                            "load_duration",
                            "vram",
                            "prompt_eval_count",
                            "eval_count",
                            "done_reason",
                        )
                    ]
                )
            results.append(dict(meta=meta, runs=runs))
            print(tag, mode, runs[0], runs[-1], flush=True)
    with (ROOT / "docs/l4d-pilot.json").open("x") as f:
        json.dump(results, f, indent=2)


if __name__ == "__main__":
    pilot()
