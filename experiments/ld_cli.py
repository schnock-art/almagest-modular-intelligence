# SPDX-License-Identifier: MPL-2.0
"""Read-only language comparison, no server required."""

import json
from audit_ld import read, replay
from ld_port import LABELS, record
from ld_world import scene, solve


def main(args):
    if len(args) != 1:
        raise ValueError("choose one L4D demonstration")
    op = args[0]
    d = read("results")
    p = d["paired"]
    if op == "compare":
        from ld_gallery import commission, PLANS

        result = dict(
            commission=[r["text"] for r in commission()],
            reading={
                k: [
                    LABELS[f][i] if i is not None else None
                    for f, i in zip(("art", "edit", "protect"), v)
                ]
                for k, v in PLANS.items()
            },
            median_call_ms={
                k: read("cost")[k]["single"]["median_ns"] / 1e6
                for k in ("small", "large")
            },
        )
    elif op == "private":
        from ld_gallery import commission
        from ld_infer import session, decode
        from ld_port import deterministic, choose

        result = []
        bank = session("1", "large")
        for r in commission():
            f = r["f"]
            row = bank[r["id"], "four"]
            codes = decode(row, f, "four")
            selected = choose(codes, deterministic(f, r["text"]), "assist")
            result.append(
                dict(
                    trace=record(
                        f,
                        r["text"],
                        {},
                        [LABELS[f][x] if x is not None else None for x in codes],
                        selected,
                        "large + scope",
                    ),
                    generation_ns=row["ns"],
                    assigned=LABELS[f][r["y"]],
                )
            )
    elif op == "candidates":
        from ld_gallery import commission

        r = commission()[1]
        result = dict(
            example=record(
                "edit",
                r["text"],
                {},
                LABELS["edit"],
                1,
                "illustrative menu, scope rules",
            ),
            four_hundred={k: v for k, v in p.items() if k.startswith("largefour")},
            saturation=read("extra")["results"]["large"],
        )
    elif op == "attribute":
        result = {}
        for kind in ("clean", "missing", "misleading", "blind"):
            w, y, v = scene(770000, "arithmetic", kind)
            result[kind] = dict(
                input=w,
                decisions={m: solve(w, m) for m in ("post", "pre", "remove")},
                external_goal=v,
            )
    elif op == "validate":
        result = dict(
            endpoint={
                k: v for k, v in p.items() if k.startswith(("validated_", "large_"))
            },
            offline=read("extra")["results"]["host"],
        )
    elif op == "delegate":
        result = {
            k: v
            for k, v in d["numeric"].items()
            if k in ("n", "small_hit", "large_hit", "smalldirect_answer", "direct_hit")
        }
    elif op == "route":
        result = {
            k: v
            for k, v in p.items()
            if k.endswith(("_hit", "_issued", "_calls", "_ns"))
        }
    elif op == "economics":
        result = {
            k: {s: v[s] for s in ("cold", "single", "direct")}
            for k, v in read("cost").items()
        }
    elif op == "gallery":
        from ld_gallery import gallery

        result = gallery()
    elif op == "review":
        result = d["forecasts"]
    elif op == "replay":
        result = replay()
    else:
        raise ValueError("unknown L4D demonstration")
    print(json.dumps(result, indent=2))
