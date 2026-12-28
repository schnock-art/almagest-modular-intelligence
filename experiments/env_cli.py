"""Synthetic references only. Gallery authorises dedicated O1 publications."""

import json, re
from time import perf_counter_ns as now
from env_trial import run, path, pin, read, guard, decide, DOMAINS
from env_lab import task, execute, render, svg, mark, INK, RED, WHITE
from o1_ports import permit, publish, encode, digest


def trace(domain, label, seed=450031):
    start = now()
    prior = read(path(1, "history"), pin())["data"]["prior"]
    t = task(domain, "relative" if label == "relative" else "absolute", seed)
    state = {"clean": (0, 0), "hidden": (0, 0), "shift": (12, 1), "relative": (12, 1)}[
        label
    ]
    end = (6, 1) if label == "hidden" else state
    d = decide(t, state, prior, "active", seed)
    result = execute(t, d["action"], end, False)
    return dict(
        schema="ami.environment.v1",
        intention=t,
        prior=prior,
        assumptions="stable transfer between references and delivery, six discrete states",
        dependencies=["shift", "channel order"]
        if domain == "art"
        else ["zero", "scale"],
        tests=["zero", "span", "blank"],
        decision=d,
        verification=result,
        elapsed_ns=now() - start,
        scope="synthetic in-memory consumer",
    )


def gallery(n):
    prefix = f"compass-{n}-"

    def export(label, b):
        file = prefix + label + ".svg"
        ticket = permit(file, digest(b))
        if publish(ticket, b, lambda: digest(b)) != b:
            raise ValueError("publication")
        return file

    record = {}
    for label in ("clean", "shift", "hidden", "relative"):
        row = trace("art", label)
        row["file"] = export(label, render(row["intention"], row["decision"]["action"]))
        record[label] = row
    for order in (5, 8, 10):
        seed = next(
            i
            for i in range(450100, 450300)
            if task("art", "absolute", i)["order"] == order
        )
        row = trace("art", "shift", seed)
        row["file"] = export(
            "order-" + str(order), render(row["intention"], row["decision"]["action"])
        )
        record[str(order)] = row
    record["marker"] = export(
        "marker",
        svg(
            [
                mark("rect", [0, 0, 256, 256], INK),
                mark("rect", [110, 110, 36, 36], WHITE),
            ]
        ),
    )
    record["patch"] = export("patch", svg([mark("rect", [0, 0, 256, 256], RED)]))
    record["measurement"] = trace("measure", "relative")
    publish(permit(prefix + "trace.json", n), encode(record), lambda: n)
    return record


def main(args):
    try:
        guard()
        op, *rest = args
        if op in ("pilot", "run", "review", "compare", "gallery"):
            if len(rest) != 1 or not re.fullmatch("[1-9][0-9]{0,4}", rest[0]):
                raise ValueError("explicit positive number required")
            n = int(rest[0])
            if op in ("pilot", "run"):
                return run("pilot" + str(n) if op == "pilot" else n, op == "pilot")
            if op in ("review", "compare"):
                from env_review import review

                return review(n)
            data = gallery(n)
        elif op in ("trace", "investigate", "inspect", "assumptions", "calibrate"):
            domain = rest[0] if rest else "art"
            label = rest[1] if len(rest) > 1 else "shift"
            if domain not in DOMAINS or len(rest) > 2:
                raise ValueError("art or measure, clean/shift/hidden/relative")
            data = trace(domain, label)
        else:
            raise ValueError("trace, run, review or gallery")
        print(json.dumps(data, indent=2))
    except (ValueError, KeyError, OSError) as e:
        raise SystemExit(f"environment refused: {e}")
