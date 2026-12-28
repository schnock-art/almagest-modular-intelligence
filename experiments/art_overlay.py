"""Post-study illustration of consequence-dependent selection. Synthetic scene only."""

import argparse
import json
import re
from l3_interaction import request
from o1_ports import PIN, digest, encode, permit, publish, result
from o1_art import BLUE, GOLD, INK, mark, raster, svg


def select(scene, axis):
    state = request(scene, axis, "ids")
    if state["status"] != "agreement":
        raise ValueError(state["question"])
    return next(iter(state["values"].values()))


def overlay(args):
    parser = argparse.ArgumentParser()
    parser.add_argument("intent")
    parser.add_argument("--out", required=True)
    a = parser.parse_args(args)
    if len(a.intent) > 256 or not re.fullmatch(
        r"highlight (the )?red objects left of the sphere\.?", a.intent.lower()
    ):
        raise ValueError("clarify the selection condition")
    if not a.out.endswith(".svg"):
        raise ValueError("SVG required")
    permit(a.out, None)
    d = result("objects")
    ticket = permit(a.out, digest(encode(d)))
    objects = [r["value"] for r in d["rows"]]
    scene = dict(complete=True, revision=d["revision"], objects=objects)
    chosen = select(scene, "image")
    # Scale, reflect the table y axis and translate into the canvas.
    marks = []
    for o in objects:
        x, y = 48 * o["x"] + 8, 208 - 48 * o["y"]
        if not (16 <= x <= 240 and 16 <= y <= 240):
            raise ValueError("outside overlay")
        marks.append(
            mark("circle", [x, y, 12], GOLD if o["id"] in chosen else BLUE, INK, 2)
        )
    b = svg(marks)
    actual = publish(ticket, b, lambda: digest(encode(result("objects"))))
    if actual != b:
        raise ValueError("changed artefact")
    pixels = raster(actual)
    for o in objects:
        expected = [239, 169, 41] if o["id"] in chosen else [36, 75, 192]
        if pixels[208 - 48 * o["y"], 8 + 48 * o["x"]].tolist() != expected:
            raise ValueError("overlay mismatch")
    print(
        json.dumps(
            dict(
                schema="o1.v1",
                contract=PIN,
                source=d,
                ids=chosen,
                file=a.out,
                scope="synthetic table point map, gold selection, blue context, centre colour check",
            )
        )
    )
