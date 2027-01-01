# SPDX-License-Identifier: MPL-2.0
"""Offline exhibit, computed examples only."""

from html import escape
import json
from pathlib import Path
from dataclasses import asdict
from wort import inspect_sentence, lexicon
from wort_flower import Book, tasks, valid
from iris_world import worlds, solve


def exhibit():
    book = Book()
    qs = tasks("schnockel", 7)
    before = book.use(qs[0])
    book.read("A Schnockel is a red flower with seven petals.")
    definition = book.history["schnockel"][0]
    student = Book()
    student.read(definition["source"])
    links = student.links("schnockel")
    del book
    outputs = [student.use(q) for q in qs]
    if not all(valid(i, v, "red", 7) for i, v in enumerate(outputs)):
        raise ValueError("preview failed")

    def view(data):
        return "<pre>" + escape(json.dumps(data, indent=2)) + "</pre>"

    def details(label, data):
        return (
            "<details><summary>"
            + escape(label)
            + "</summary>"
            + view(data)
            + "</details>"
        )

    html = """<!doctype html><meta charset=utf-8><title>XXX · The first Schnockel</title>
    <style>body{background:#f8f4e9;color:#173b38;margin:auto;max-width:850px;padding:5vw;font:18px/1.5 Georgia}h1{font-size:3em;margin:0}summary,button{cursor:pointer;padding:12px}details{border-bottom:1px solid #9fb5ac}button{background:#173b38;color:white;border:0;border-radius:24px}pre{max-height:340px;overflow:auto;font-size:14px;background:white;padding:1em}svg{display:block;width:100%}small{letter-spacing:.14em}</style>
    <small>EXHIBITION XXX / SCRIPTED LOCAL PREVIEWS</small><h1>The first Schnockel</h1>
    <p>Pick a word. Each link has a source. Unsupported senses remain visible.</p>"""
    d = lexicon()
    for w in ["left", "count", "orange", "light"]:
        html += details(w, [asdict(x) for x in d[w]])
    html += "<h2>Whose left?</h2>Subject → direction → reference. Swap participants and invert the direction to keep the same plan."
    for q in [
        "count red objects left of the green object",
        "count red objects where the green object is right of them",
        "count red objects left or right of the green object",
    ]:
        html += details(q, inspect_sentence(q))
    for j in range(100):
        docs = worlds("wort/gallery/" + str(j))
        pairs = [[solve((0, 0, 0, r, 0), x) for r in (0, 1)] for x in docs]
        if pairs[0][0][1] == pairs[0][1][1] and pairs[1][0][1] != pairs[1][1][1]:
            break
    else:
        raise ValueError("missing witness")
    html += details(
        "Compare left and right on two scenes · matching counts can diverge", pairs
    )
    html += (
        f'<h2>Draw a Schnockel → {before}</h2><button onclick="document.getElementById(\'lesson\').hidden=false">Teach a second reader from the definition</button><section hidden id="lesson">'
        + view(definition)
        + details("Inspect grounded edges", links)
    )
    html += "<p>The second ledger re-parsed the evidence after export. No K grant. Verified geometry before display.</p>"
    for i, (q, v) in enumerate(zip(qs, outputs)):
        html += details(q, v)
        if i < 3:
            html += '<svg viewBox="0 0 320 90">'
            for z in v:
                html += (
                    f'<g transform="translate({z["x"]},45)">'
                    + "".join(
                        f'<circle cx="{x}" cy="{y}" r="7" fill="#be3429"/>'
                        for x, y in z["points"]
                    )
                    + '<circle r="11" fill="#eab744"/></g>'
                )
            if i == 2:
                for x, r in [(220, 30), (280, 20)]:
                    html += "".join(
                        f'<ellipse cx="{x}" cy="{45 - r * 0.55}" rx="{r * 0.32}" ry="{r * 0.45}" transform="rotate({a} {x} 45)" fill="#36669a"/>'
                        for a in range(0, 360, 60)
                    )
            html += "</svg>"
    return html + "</section>"


def show():
    path = Path(__file__).resolve().parents[1] / "target/wort-gallery.html"
    path.write_text(exhibit(), encoding="utf8")
    print(path.as_uri())
