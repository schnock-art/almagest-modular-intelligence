"""Explicit simulation, trace and delivery commands. No implicit last-session state."""

import argparse, json, re
from i_studio import (
    imagine,
    brief,
    exhibit,
    art,
    digest,
    encode,
    publish,
    permit,
    raster,
    sense,
    GOLD,
)
from i_consumer import judge
from o1_ports import guard
from i_study import run

DEFAULT = "Draw a symmetrical mandala using three colours and twelve repeated geometric motifs."


def parse(text):
    if len(text) > 256:
        raise ValueError("brief too long")
    if text.lower().rstrip(".") == DEFAULT.lower().rstrip("."):
        return brief("wheel", 12, 100)
    m = re.fullmatch(r"(wheel|tiles|mirror|gasket) ([1-9][0-9]?)", text)
    if not m:
        raise ValueError("use wheel N, tiles N, mirror N or gasket DEPTH")
    return brief(m[1], int(m[2]), 100)


def commit(trace, name):
    g = trace["goal"]
    p = trace["predictions"][trace["selected"]]
    if not p["valid"]:
        raise ValueError("no admissible prediction")
    actual = exhibit(g, p["candidate"], name)
    if digest(actual) != p["sha"]:
        raise ValueError("prediction changed")
    v = judge(g, actual)
    trace["observed"] = dict(
        state="readback",
        file=name,
        sha=digest(actual),
        verdict=v,
        discrepancies=dict(
            intended_minus_predicted=g["count"] - p["observables"]["count"],
            observed_minus_predicted=v["count"] - p["observables"]["count"],
            intended_minus_observed=g["count"] - v["count"],
            area_delta=v["area"] - p["observables"]["area"],
        ),
    )
    if not v["valid"]:
        raise ValueError("failed independent consumer")


def gallery(num):
    prefix = f"studio-{num}-"
    trace = imagine(parse(DEFAULT))
    commit(trace, prefix + "chosen.svg")
    for kind in ("bloom", "weave", "tree", "spiral"):
        ticket = permit(prefix + kind + ".svg", kind)
        b = art(kind)
        actual = publish(ticket, b, lambda: kind)
        if actual != b or raster(b).std() < 10:
            raise ValueError("ink")
    for i, p in enumerate(trace["predictions"][:4]):
        exhibit(trace["goal"], p["candidate"], prefix + f"preview-{i}.svg")
    g = parse("mirror 6")
    c = dict(trace["predictions"][0]["candidate"], ink=GOLD, front=False, radius=7)
    history = []
    for stage in ("before", "after"):
        b = exhibit(g, c, prefix + stage + ".svg")
        obs = sense(raster(b))
        history.append(dict(name=stage, candidate=c, obs=obs, verification=judge(g, b)))
        if obs["count"] < g["count"]:
            c = dict(c, front=True)
    trace["controlled_layer_example"] = history
    publish(permit(prefix + "trace.json", num), encode(trace), lambda: num)
    return trace


def main(command, args):
    try:
        guard()
        if command in ("i1", "i2"):
            op, num = args
            if not re.fullmatch("[1-9][0-9]{0,4}", num):
                raise ValueError("run number")
            if op in ("run", "pilot"):
                return run(int(num), op == "pilot")
            if op in ("review", "compare"):
                from i_review import review

                return review(int(num))
            if op != "gallery":
                raise ValueError("pilot/run/review/gallery N")
            data = gallery(num)
        else:
            parser = argparse.ArgumentParser()
            parser.add_argument("brief", nargs="?", default=DEFAULT)
            parser.add_argument("--count", type=int, default=8)
            if command == "draw":
                parser.add_argument("--out", required=True)
            a = parser.parse_args(
                args[1:]
                if args[:1]
                in (
                    ["--selected"],
                    ["alternatives"],
                    ["compare"],
                    ["trace"],
                    ["inspect"],
                )
                else args
            )
            if command == "draw":
                permit(a.out, None)
            data = imagine(parse(a.brief), a.count)
            if command == "draw":
                commit(data, a.out)
        print(json.dumps(data, indent=2))
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"studio refused: {exc}")
