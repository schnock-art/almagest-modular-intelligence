"""Opt-in O1 command surface."""

import argparse
import json
import re
import time

from o1_art import gallery, observe, parse, raster, svg
from o1_judge import score
from o1_ports import (
    MANIFEST,
    PIN,
    consume,
    destination,
    digest,
    encode,
    execute,
    guard,
    permit,
    plan,
    publish,
    result,
)
from o1_trial import cycle, evaluate, run


def intend(q):
    if len(q) > 256:
        raise ValueError("request ceiling")
    s = q.lower().rstrip(".")
    if re.fullmatch(
        r"create a csv containing both (instrument|temperature) readings,? (their difference and measurement uncertainty|and their difference)",
        s,
    ):
        return "panel"
    if s == "create a json report describing the objects in this scene":
        return "objects"
    if s in (
        "table",
        "panel",
        "objects",
        "document",
        "resource",
        "graph",
        "function",
        "statistics",
        "trace",
    ):
        return s
    return parse(q)


def render(q, name, verify=False):
    guard()
    t = time.perf_counter_ns()
    goal = intend(q)
    if not name:
        raise ValueError("explicit --out required")
    ext = name.split(".")[-1]
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,48}\.(csv|json|txt|svg)", name):
        raise ValueError("invalid destination")
    if q.lower().startswith("create a ") and q.split()[2].lower() != ext:
        raise ValueError("format conflict")

    def source():
        return result(goal) if isinstance(goal, str) else goal

    path = destination(name)
    if not verify:
        permit(name, None)
    d = source()

    def rev():
        return digest(encode(source()))

    if verify:
        if path.resolve() != path or path.stat().st_size > 65536:
            raise ValueError("invalid file")
    else:
        auth = permit(name, digest(encode(d)))
    if isinstance(goal, str):
        p = plan(goal, ext)
        b = execute(d, p)
    else:
        if ext != "svg":
            raise ValueError("requires SVG")
        p = ["layout", "passive svg"]
        scene = gallery(goal)
        b = svg(scene)
    actual = path.read_bytes() if verify else publish(auth, b, rev)
    record = dict(intent=q, goal=d, manifest=PIN, route=p, file=name, size=len(actual))
    if isinstance(goal, str):
        ok = consume(actual, ext, d)
    else:
        ok = b == actual
        if ok:
            rgb = raster(actual)
            record.update(scene=scene, red_regions=observe(rgb))
            if goal[2]:
                ok = score(goal, b, rgb)
            else:
                record["limit"] = "exact replay and visible ink only"
                ok = bool((rgb < 200).any())
    record.update(verified=ok, ns=time.perf_counter_ns() - t)
    return record


def demo(n):
    out = []
    for kind, count in [
        ("motif", 12),
        ("star", 7),
        ("network", 8),
        ("rings", 6),
        ("plot", 3),
    ]:
        goal = (kind, count, 0)
        auth = permit(f"art-{n}-{kind}.svg", digest(encode(goal)))
        b = svg(gallery(goal))
        actual = publish(auth, b, lambda: digest(encode(goal)))
        if actual != b or not (raster(actual) < 200).any():
            raise ValueError("gallery readback")
        out.append(auth[1])
    row = evaluate(cycle(("square", 5, 8), "stroke", "combined", f"art-{n}-before.svg"))
    row.update(
        intent="Draw five red circles inside a blue square without overlapping.",
        controlled=True,
        gallery=out,
    )
    auth = permit(f"art-{n}-history.json", PIN)
    publish(auth, encode(row), lambda: PIN)
    return row


def main(command, args):
    try:
        guard()
        if command == "o1":
            op, num = args
            if not re.fullmatch("[1-9][0-9]{0,5}", num):
                raise ValueError("positive run number")
            if op in ("pilot", "run"):
                return run(int(num), op == "pilot")
            if op in ("review", "compare"):
                from o1_review import review

                return review(int(num))
            if op != "gallery":
                raise ValueError("pilot/run/review/gallery N")
            data = demo(num)
        elif args == ["inspect"]:
            data = dict(contract=MANIFEST, pin=PIN)
        else:
            parser = argparse.ArgumentParser()
            verify = args[:1] in (["verify"], ["validate"])
            parser.add_argument("intent")
            parser.add_argument("--out", required=True)
            a = parser.parse_args(
                args[1:] if verify or args[:1] == ["render"] else args
            )
            data = render(a.intent, a.out, verify)
        print(json.dumps(data, indent=2))
        if data.get("verified") is False:
            raise SystemExit(1)
    except (ValueError, OSError, KeyError) as e:
        raise SystemExit(f"O1 refused: {e}")
