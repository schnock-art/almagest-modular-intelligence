# SPDX-License-Identifier: MPL-2.0
"""XXIX, scripted garden. Render only local L4A plates."""

import json
from iris_world import scene, typed, solve, oracle, check
from iris_learn import repair
from iris_ambiguity import investigate


def show(path, model):
    from ling_gallery import plate

    docs = []
    for j in range(2):
        doc = scene("garden" + str(j), 8)
        doc["objects"] = doc["objects"][:5]
        for i, (o, c) in enumerate(
            zip(doc["objects"], ("red", "red" if j else "blue", "green", "blue", "red"))
        ):
            o.update(color=c, x=i, y=i, shape="cube" if i in (1, 4) else "sphere")
        docs.append(doc)
    left = (0, 0, 0, 0, 0)
    right = (0, 0, 0, 1, 0)
    examples = [
        (
            "Direct",
            "count red objects to the left of the green object",
            [left],
            "paired",
        ),
        (
            "Reversed",
            "count red objects with the green object to the right of them",
            [left],
            "paired",
        ),
        (
            "Literal mistake",
            "count red objects to the right of the green object",
            [right],
            "paired",
        ),
        ("Typo", "count rde objects to the left of the green object", [left], "paired"),
        (
            "Two readings",
            "count red objects left or right of the green object",
            [left, right],
            "paired",
        ),
        (
            "Only the total now",
            "count red objects left or right of the green object",
            [left, right],
            "now",
        ),
        (
            "Negation",
            "are there no red objects to the left of the green object",
            [(2, 0, 0, 0, 0)],
            "paired",
        ),
        (
            "Composition",
            "count red cubes to the right of the green object",
            [(0, 0, 0, 1, 1)],
            "paired",
        ),
    ]
    cards = []
    for label, q, goals, purpose in examples:
        pred = model.routes(q)
        decision, paths, axis = investigate(goals, len(goals), True, docs, purpose)
        views = []
        for doc in docs:
            results = []
            for g in goals:
                binding, y = solve(g, doc)
                check((binding, y) == oracle(g, doc), "gallery binding")
                flags = [i in binding[1] for i in (0, 1, 3, 4)]
                svg, pixels = plate(flags, 0)
                check(pixels == list(map(int, flags)), "garden readback")
                results.append(
                    dict(
                        art=svg.decode() if isinstance(svg, bytes) else svg,
                        answer=y,
                        goal=typed(g),
                        ids=binding[1],
                    )
                )
            views.append(results)
        cards.append(
            dict(
                label=label,
                q=q,
                decision=decision,
                purpose=purpose,
                views=views,
                learned=typed(pred["role"]),
                literal=typed(pred["literal"]),
                swap=bool(pred["reverse"]),
                proposal=repair(q),
            )
        )
    dest = path / "perspective.html"
    dest.write_text(
        """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>A Matter of Perspective</title>
<style>body{background:#f8f4e7;color:#142b37;max-width:1040px;margin:5vh auto;padding:18px;font:18px Georgia}h1{font:3em Georgia;margin:12px 0}button{border:1px solid #947249;color:inherit;padding:10px;background:none;cursor:pointer;font:15px Georgia}button.on,#change{background:#143743;color:white}section,main{display:flex;flex-wrap:wrap;gap:18px}article{flex:1;min-width:260px}svg{width:240px;height:240px}small{letter-spacing:.16em}pre{white-space:pre-wrap;font:14px/1.6 monospace;background:#e9e4d2;padding:15px}b{color:#9f314b}#bed{font-size:28px;letter-spacing:.3em}footer{border-top:1px solid #947249;padding-top:1em}</style>
<small>NODIAN EXHIBITION XXIX · SCRIPTED STUDY</small><h1>A Matter of Perspective</h1>
<nav></nav><h2></h2><div id=bed></div><p>Positions 0–4 from left to right. The green marker is at 2. Cubes occupy 1 and 4.</p><button id=change></button>
<p id=purpose></p><main></main><p>Each reference plate shows the four flowers without the marker. Crimson marks matching members. Blue marks the rest.</p>
<details open><summary>What the specialist inferred</summary><pre></pre></details><footer>Reference alternatives are scripted. A preview grants no authority. For the current total, two different selections can agree. Change the garden to test that agreement.</footer>
<script>const cards="""
        + json.dumps(cards)
        + """;
let selected=1,world=0;
const el=s=>document.querySelector(s);
function draw(){const c=cards[selected];el('h2').textContent=c.q;
el('#bed').textContent=world?'🔴🔴🟢🔵🔴':'🔴🔵🟢🔵🔴';
el('#change').textContent=world?'Restore original garden':'Turn flower 1 red';
el('#purpose').textContent=(c.purpose==='paired'?'Both gardens':'Original total only')+' · '+c.decision+(world&&c.purpose==='now'?' · changed scene outside original scope':'');
el('main').replaceChildren();for(const r of c.views[world]){const a=document.createElement('article');a.innerHTML=r.art+'<p><b>'+r.goal.relation+' · '+r.goal.op+' = '+r.answer+'</b> · members '+JSON.stringify(r.ids)+'</p>';el('main').append(a)}
el('pre').textContent='Raw spelling proposal: '+c.proposal+'\\nPredicted swap: '+c.swap+'\\nLiteral: '+JSON.stringify(c.literal)+'\\nTransformed: '+JSON.stringify(c.learned)+'\\nReference: '+JSON.stringify(c.views[world].map(r=>r.goal));
document.querySelectorAll('nav button').forEach((b,i)=>b.className=i===selected?'on':'')}
cards.forEach((c,i)=>{const b=document.createElement('button');b.textContent=c.label;b.onclick=()=>{selected=i;draw()};el('nav').append(b)});el('#change').onclick=()=>{world=1-world;draw()};draw()</script>""",
        encoding="utf8",
    )
    print(dest)
