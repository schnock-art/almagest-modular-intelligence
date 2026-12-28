"""An Intention, Many Worlds. Staff-curated ornament outside the scored symbol alphabet."""

import json
from dataclasses import asdict
from math import sin, cos, tau, atan2
from f12_gallery import paper, curve, disk
from f34_art import GOLD, WHITE, INK, mark, svg, paint, build, grade, features, valid
from f34_session import interpretation, chain
from f34_text import parse
from f34_reference import judge
from f34_extra import message, receive
from a43_demo import garden
from f12_core import inspect
from i_studio import raster
from i_study import send
from m314_store import ROOT, digest

ROOTDIR = ROOT / "docs/f34-gallery"
BRIEF = "Draw a garden with five mostly warm flowers."
DIALOG = [
    "Make the flowers warmer.",
    "Move the tallest flower slightly to the left.",
    "Keep the tallest flower unchanged.",
    "Make the arrangement slightly less symmetrical.",
    "Restore the original.",
]


def decorate(g, ps, mode):
    # Only locally regenerated O1 layers, unique identifiers, shared 64-mark limit.
    bg, ink, accent = [(INK, GOLD, WHITE), (WHITE, INK, GOLD), (GOLD, INK, WHITE)][mode]
    m = paper(bg)
    for r in (114, 119):
        m.append(disk(128, 128, r, "none", ink, 1))
    if mode == 0:
        for j in range(8):
            v = []
            for i in range(64):
                a = tau * i / 63
                r = 76 + 17 * sin(5 * a + 0.3 * j) + 6 * cos(9 * a) + 3 * j
                v.extend([128 + r * cos(a), 128 + r * sin(a)])
            m.append(mark("polyline", v, "none", ink, 1))
    elif mode == 1:
        for i in range(10):
            a = tau * i / 10
            m.append(mark("polygon", curve(128, 128, a, 106, 16, 22), accent, ink, 1))
    else:
        for j in range(9):
            v = []
            for i in range(64):
                a = i * 0.1
                v.extend(
                    [
                        i * 4.1,
                        130
                        + 49 * sin(a + j * 0.27)
                        + 23 * cos(a * 3 - j * 0.2)
                        + 10 * j,
                    ]
                )
            m.append(mark("polyline", v, "none", ink, 2))
    if g.layout == "ring":
        for p in ps:
            a = atan2(p.y - 128, p.x - 128)
            m.append(mark("polygon", curve(128, 128, a, 65, 9, 10), ink, accent, 1))
        m.append(disk(128, 128, 9, accent, ink, 2))
    for p in ps:
        m.append(disk(p.x, p.y, 18, INK, accent, 2))
        m.append(disk(p.x, p.y, 21, "none", ink, 1))
    base = svg(m).decode().splitlines()[:-1]
    layer = paint(g, ps).decode().splitlines()[2:-1]
    assert len(layer) + len(m) <= 64
    data = "\n".join(
        base + [v.replace('id="m', 'id="symbol') for v in layer] + ["</svg>"]
    ).encode()
    assert len(data) <= 65536
    return data


def works():
    out = {}

    def add(name, text, goal, ps, mode, seed, **meta):
        blob = decorate(goal, ps, mode)
        out[name] = (
            blob,
            dict(
                request=interpretation(text),
                goal=asdict(goal),
                parts=[asdict(p) for p in ps],
                seed=seed,
                mode=mode,
                **meta,
            ),
        )

    def pick(name, text, seed, mode, which=0):
        g = parse(text)["goals"][which]
        ps = [build(g, seed, i, "aware") for i in range(8)]
        ranks = [grade(g, features(p)) if valid(g, p) else -1 for p in ps]
        j = ranks.index(max(ranks))
        add(name, text, g, ps[j], mode, seed, selected=j, scores=ranks, reading=which)

    for i in range(3):
        pick(f"world{i}", BRIEF, 6000000 + i, i)
    for i, t in enumerate(("mostly cool", "mostly warm", "warm")):
        pick(f"heat{i}", f"Draw five {t} flowers in a ring.", 6000010, 0)
    for i, state in enumerate(chain(BRIEF, DIALOG, 6000020)):
        add(
            f"edit{i}",
            BRIEF,
            state.goal,
            state.parts,
            1,
            6000020,
            history=DIALOG[:i],
            locked=state.locked,
        )
    for i in range(2):
        pick(f"scope{i}", "Draw four cool flowers in a row or a ring.", 6000030, 2, i)
    pick("winter", "Draw five melancholic flowers in a ring.", 6000040, 0)
    text = "Draw five mostly warm flowers in a ring far apart."
    g = parse(text)["goals"][0]
    ps = build(g, 6000050, 1, "coherent")
    wire = message(g, "words", None)
    add("sender", text, g, ps, 0, 6000050, wire=wire)
    q = receive("words", wire)
    add("receiver", wire, q, build(q, 6000060, 2, "aware"), 2, 6000060, wire=wire)
    x = 127
    for i, (verb, mask) in enumerate(
        (
            ("Keep the original.", 0),
            ("Change the palette.", 8),
            ("Turn the ring.", 32),
            ("Reconnect the neighbours.", 16),
        )
    ):
        x ^= mask
        out[f"ship{i}"] = (
            garden(x),
            dict(
                instruction=verb,
                state=x,
                mask=mask,
                source="a43_demo",
                parent=i - 1 if i else None,
            ),
        )
    return out


def gallery(write=False):
    from f34_text import Goal

    report = {}
    for name, (blob, info) in works().items():
        path = ROOTDIR / (name + ".svg")
        if write:
            _, readback = send(["f34", name], blob)
            with path.open("xb") as f:
                f.write(readback)
        if path.read_bytes() != blob:
            raise ValueError("changed panel")
        rgb = raster(blob)
        ok = judge(Goal(**info["goal"]), rgb) if "goal" in info else inspect(rgb, 5)[0]
        report[name] = dict(**info, digest=digest(blob), visible=ok)
    dest = ROOTDIR / "catalogue.json"
    if write:
        with dest.open("x") as f:
            json.dump(report, f, indent=2)
            f.write("\n")
    if json.loads(dest.read_text()) != json.loads(json.dumps(report)):
        raise ValueError("changed catalogue")
    return {k: v["visible"] for k, v in report.items()}
