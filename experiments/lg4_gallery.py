# SPDX-License-Identifier: MPL-2.0
"""Exhibition XXXI. Fixed author inputs only."""

import json
import math
from lg4 import Graph, lesson, accept, correction, require, Ledger
from lg4_audit import totals
from wort_flower import Book, valid


def garden():
    book = Book()
    require(book.read("A Schnockel is a red flower with seven petals."))
    d = book.history["schnockel"][0]
    return {
        "Schnockel": ["flower", d["color"], d["petals"]],
        "Mondschneck": ["flower", "blue", 5],
        "Blümpling": ["group", ["Schnockel", 3]],
        "Doppelblümpling": ["group", ["Blümpling", 2]],
        "Morgenstern": ["ring", ["Schnockel", 1], ["Mondschneck", 5]],
        "Schnockergarten": ["square", ["Blümpling", 4]],
    }


def render(g, k, rotation):
    flowers = []

    def place(key, x, y, r):
        op, *args = g.rows[key]
        if op == "flower":
            color, n = args
            if color == "red":
                b = Book()
                b.teach("schnockel", color, n, "Iris")
                v = b.use("draw a schnockel")
                require(valid(0, v, color, n))
                points = v[0]["points"]
            else:
                points = [
                    (17 * math.cos(i * math.tau / n), 17 * math.sin(i * math.tau / n))
                    for i in range(n)
                ]
            flowers.append((x, y, color, points))
            return
        for j, (child, count) in enumerate(args):
            for i in range(count):
                angle = (
                    rotation
                    + i * math.tau / count
                    + (math.pi / 4 if op == "square" else 0)
                )
                distance = 0 if count == 1 else r
                place(
                    child,
                    x + distance * math.cos(angle),
                    y + distance * math.sin(angle),
                    r * 0.31,
                )

    place(k, 0, 0, 150)
    if g.rows[k][0] == "square":
        centers = []
        for i in range(0, len(flowers), 3):
            group = flowers[i : i + 3]
            centers.append(tuple(sum(f[j] for f in group) / 3 for j in (0, 1)))
            require(
                all(abs(math.dist(f[:2], centers[-1]) - 46.5) < 1e-6 for f in group)
            )
        sides = sorted(
            round(math.dist(a, b), 5)
            for i, a in enumerate(centers)
            for b in centers[:i]
        )
        require(
            len(sides) == 6
            and sides[0] == sides[3]
            and sides[4] == sides[5]
            and sides[4] > sides[0]
        )
    if g.rows[k][0] == "ring":
        require(flowers[0][:2] == (0, 0) and flowers[0][2] == "red")
        require(
            all(
                f[2] == "blue" and abs(math.hypot(*f[:2]) - 150) < 1e-6
                for f in flowers[1:]
            )
        )
    expected, _ = totals(g.rows, [[k, 1]])
    for c in ("red", "blue"):
        subset = [p for x, y, color, p in flowers if color == c]
        require(
            len(subset) == expected.get(c, 0)
            and sum(map(len, subset)) == expected.get(c + " petals", 0)
        )
    svg = []
    for i, (x, y, c, points) in enumerate(flowers):
        require(all(math.dist((x, y), f[:2]) > 50 for f in flowers[:i]))
        ink = "#bf3454" if c == "red" else "#266aa8"
        for dx, dy in points:
            svg.append(f'<circle cx="{x + dx}" cy="{y + dy}" r="6" fill="{ink}"/>')
        svg.append(f'<circle cx="{x}" cy="{y}" r="10" fill="#e6ad31"/>')
    return "".join(svg)


def exhibit(base):
    rows = garden()
    iris = Ledger(rows, {k: [k] for k in rows})
    old = iris.at(0)
    roots = ["Schnockergarten", "Morgenstern"]
    linden = accept(lesson(old, roots, {}, "selective"), {})
    willow = accept(lesson(linden, roots, {}, "selective", "Linden"), {})
    iris.event("correct", "Schnockel", ["flower", "red", 8], "Iris recount")
    new = iris.at(0)
    require(
        correction(7, 7, 8, 8, True, False) and not correction(8, 7, 9, 8, True, False)
    )
    revised = Graph(willow.rows)
    revised.repair("Schnockel", new.rows["Schnockel"])
    cards = []
    for label, g, angle in [
        ("Iris · v1", old, 0),
        ("Linden · Iris lesson", linden, 0.28),
        ("Willow · via Linden", willow, 0.54),
        ("Iris · correction v2", new, 0),
        ("Willow · recount accepted, stale proposal rejected", revised, 0.54),
    ]:
        for k, row in g.rows.items():
            total = sum(v for x, v in g.read(k).items() if x.endswith(" petals"))
            cards.append([label, k, row, total, render(g, k, angle)])
        q = ["group", [roots[0], 2], [roots[1], 1]]
        result = g.serve(q)
        require(result == totals(g.rows, q[1:])[0])
        total = sum(v for key, v in result.items() if key.endswith(" petals"))
        scene = "".join(
            f'<g transform="translate({x},0) scale(.34)">{render(g, key, angle)}</g>'
            for x, key in zip((-158, 0, 158), (roots[0], roots[1], roots[0]))
        )
        cards.append([label, "Two gardens with a Morgenstern between", q, total, scene])
    html = """<!doctype html><meta charset=utf-8><title>XXXI · The first Schnockergarten</title>
<style>body{background:#f7f4ea;color:#193932;margin:5vh auto;max-width:850px;font:18px Georgia}select,button{font:inherit;padding:.5em;background:white;border:1px solid #376}svg{display:block;height:53vh;max-width:100%;margin:auto}pre{white-space:pre-wrap}</style>
<small>EXHIBITION XXXI / SCRIPTED LOCAL STUDY</small><h1>The first Schnockergarten</h1>
<p>Iris learns six words. Linden receives just the garden and star with their prerequisites. Willow turns the same plan again. A recount changes the red flower. The blue one keeps its five petals.</p>
<select id="pick"></select><button id="next">Next →</button><svg viewBox="-240 -240 480 480"></svg><h2></h2><pre></pre>
<script>const cards=DATA,p=document.querySelector('select');
cards.forEach(([s,k],i)=>p.add(new Option(s+' / '+k,i)));
function draw(){let [s,k,r,n,art]=cards[p.selectedIndex];document.querySelector('svg').innerHTML=art;
document.querySelector('h2').textContent=k+' · '+n+' petals';
document.querySelector('pre').textContent=s+' → '+k+' → '+JSON.stringify(r)+' · preview only'}
p.onchange=draw;document.querySelector('button').onclick=()=>{p.selectedIndex=(p.selectedIndex+1)%cards.length;draw()};draw()</script>"""
    dest = base / "XXXI.html"
    dest.write_text(html.replace("DATA", json.dumps(cards)), encoding="utf8")
    print(dest)
