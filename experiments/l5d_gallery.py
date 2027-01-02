# SPDX-License-Identifier: MPL-2.0
"""Scripted local exhibition. No user text enters HTML."""

from html import escape
from math import cos, sin, tau
from xml.etree import ElementTree as ET
from l5d import Session
from lg4 import require

SCRIPT = [
    ("i want red or blue", "Two colours would change the drawing. Is it the first?"),
    ("no", "The second colour becomes the first settled commission."),
    ("lune means a red 5 petal flower", "A word enters the local vocabulary."),
    ("twins means 2 lune", "Two flowers now depend on one definition."),
    ("i generally prefer purple", "A preference leaves the commission blue."),
    ("make it red just this once", "An exception awaits one preview."),
    ("preview", "Red for this view. The next preview returns to blue."),
    ("preview", "The earlier commission survives."),
    (
        "lune means a yellow 8 petal flower",
        "A permanent correction reaches both twins.",
    ),
    ("count petals in twins", "The old answer would have been ten."),
    ("i generally prefer yellow", "A new preference, still a blue commission."),
    ("i now want purple", "The commission changes too."),
    ("never mind", "Withdrawal leaves the preference and vocabulary intact."),
    ("return to the original", "The first settled colour returns."),
    ("i meant red", "A correction of meaning. Did that repaint the garden?"),
    (
        "preview",
        "No. The reader kept intention separate. The speaker must be explicit.",
    ),
    ("i now want red", "The speaker settles the surrounding colour."),
    ("only change the bottom row to purple", "The final border has its own scope."),
]


def draw(colour, petals, centre, bottom):
    palette = dict(red="#e26859", blue="#56a9d9", yellow="#f4c962", purple="#ae90db")
    marks = []
    for j in range(12):
        x, y = 85 + 145 * (j % 4), 85 + 140 * (j // 4)
        inner = j in (5, 6)
        n = petals if inner else 7
        fill = palette[centre if inner else bottom if j >= 8 else colour]
        for k in range(n):
            theta = tau * k / n + j * 0.36
            marks.append(
                f'<circle cx="{x + 27 * cos(theta):.2f}" cy="{y + 27 * sin(theta):.2f}" r="15" fill="{fill}"/>'
            )
        marks.append(f'<circle cx="{x}" cy="{y}" r="14" fill="#fff3cc"/>')
    return (
        '<svg viewBox="0 0 605 450" xmlns="http://www.w3.org/2000/svg">'
        + "".join(marks)
        + "</svg>"
    )


def verify(svg, index):
    # Independent scene schedule and radial geometry checks.
    nodes = list(ET.fromstring(svg))
    outer = ["#56a9d9"] * 18
    for i in (5, 6, 16, 17):
        outer[i] = "#e26859"
    outer[11] = "#ae90db"
    outer[12] = "#f4c962"
    for j in range(12):
        colour = outer[index]
        n = 7
        if j in (5, 6) and index >= 2:
            n, colour = (5, "#e26859") if index < 8 else (8, "#f4c962")
        if index == 17 and j >= 8:
            colour = "#ae90db"
        for k in range(n + 1):
            node = nodes.pop(0)
            dx = float(node.get("cx")) - 85 - 145 * (j % 4)
            dy = float(node.get("cy")) - 85 - 140 * (j // 4)
            require(abs(dx * dx + dy * dy - (729 if k < n else 0)) < 0.5, "radius")
            require(node.get("fill") == (colour if k < n else "#fff3cc"), "palette")
    require(not nodes)


def gallery():
    s = Session()
    pages = []
    for i, (phrase, note) in enumerate(SCRIPT):
        answer = s.say(phrase)
        v = s.voices["A"]
        colour = (
            answer[1]
            if phrase == "preview"
            else v.get("once") or v.get("want") or v.get("prefer")
        ) or "blue"
        _, centre, n = v.rows.get("lune", ["flower", colour, 7])
        art = draw(colour, n, centre, v.get("bottom") or colour)
        verify(art, i)
        changed = [k for k, vs in v.versions.items() if vs[-1][0] == i + 1]
        evidence = escape("\n".join(map(str, s.history)))
        pages.append(f"""<section {"hidden" if i else ""}><div>{art}</div>
        <article><small>TURN {i + 1} / 18</small><h2>“{phrase}”</h2><p>{note}</p>
        <code>{escape(str(answer))}</code><p>Writes {len(changed)} · {", ".join(changed)}</p>
        <p>Open choices {v.get("alternatives") or "none"}</p>
        <details><summary>Vocabulary and versions</summary><pre>{escape(str(dict(v.versions)))}</pre></details>
        <details><summary>Evidence</summary><pre>{evidence}</pre></details></article></section>""")
    return """<!doctype html><meta charset=utf-8><title>The Garden We Imagined Together</title>
    <style>body{background:#102e2d;color:#fff3cc;margin:5vw;font:18px/1.5 Georgia}
    section:not([hidden]){display:grid;grid-template-columns:55% 45%}article{padding:2vw}
    pre,code{white-space:pre-wrap;overflow-wrap:anywhere;font-size:14px}
    input{width:65%;accent-color:#f4c962}summary{cursor:pointer}small{letter-spacing:.2em}
    @media(max-width:700px){section:not([hidden]){display:block}}</style>
    <small>XXXV · SCRIPTED / L5D</small><h1>The Garden We Imagined Together</h1>
    <label>Earlier <input type=range min=0 max=17 value=0 oninput="document.querySelectorAll('section').forEach((p,i)=>p.hidden=i!=this.value)"> Later</label>
    <p>Blue is the provisional canvas. Compare turns 5 and 11. The twin positions are fixed by the artist.</p>
    """ + "".join(pages)
