# SPDX-License-Identifier: MPL-2.0
"""Exhibition XXXVI. All examples public and invented."""

import json
from pathlib import Path
from l5d1 import DOMAINS, Frame, parse, execute, policy, groups
from l5d import read
from random import Random


def frames():
    for role, values in DOMAINS.items():
        a, b = values.split()[:2]
        yield Frame(role, (a, b), a)


def show(q, text):
    e = parse(q, text, "repair")
    if not text.strip():
        return "Blank line. The question stays open."
    if not e:
        return (
            "Unresolved. Name an offered value, reject both with neither, or say stop."
        )
    return f"{e.action} · {e.role} · {e.args} · {e.scope} · positive={e.positive}\nPreview {execute(q, e)}\nIntent remains unverified. No grant or external action."


def studio():
    qs = list(frames())
    print(
        "Iris and Linden / 24 local previews. /1 to /9 switches question. stop ends the session."
    )
    q = qs[0]
    for _ in range(24):
        try:
            s = input(f"{q.role} {q.values}, previous {q.prior or 'unknown'} > ")
        except EOFError:
            return
        if len(s) > 120:
            print("Use at most 120 characters.")
            continue
        if s in [f"/{i}" for i in range(1, 10)]:
            q = qs[int(s[1:]) - 1]
            continue
        print(show(q, s))
        e = parse(q, s, "repair")
        if e and e.action == "withdraw":
            return
        nxt = execute(q, e)
        if isinstance(nxt, Frame):
            q = nxt


def gallery():
    examples = [
        "The second one.",
        "The other one.",
        "Neither.",
        "Both.",
        "Same as before.",
        "Actually green.",
        "I meant the stems.",
        "A little more.",
        "red",
        "rde",
        "Schnock sez bluuup!",
        "stop",
    ]
    rows = [
        [f"{q.role} · {q.values[0]} or {q.values[1]}?", [show(q, s) for s in examples]]
        for q in frames()
    ]
    pool = (0, 1, 2, 4, 6)
    decide, _ = policy([1] * 16, 1)
    plans = []
    for k in (0, 1, 2, 3):
        i = decide(pool, k, "budget", Random(1))
        plans.append(
            "No questions left. Preserve all five."
            if i is None
            else f"Ask about bit {i}. Possible survivors {groups(pool, i)}"
        )
    legacy = str(read("red"))
    return """<!doctype html><meta charset=utf-8><title>The Question Before the Answer</title>
<style>body{background:#12262b;color:#fff4db;font:18px/1.55 Georgia;max-width:800px;margin:5vh auto;padding:1em}h1{font-size:clamp(36px,6vw,68px);line-height:1.03}small,h2,label{color:#ffc680}select,pre{font:16px/1.6 monospace;padding:12px;border:1px solid #82cabc;background:#193b40;color:white;white-space:pre-wrap;overflow-wrap:anywhere;max-width:100%}canvas{width:100%}label{display:block;margin-top:1rem}</style>
<small>XXXVI &nbsp; / &nbsp; IRIS + LINDEN</small><h1>The Question Before the Answer</h1>
<canvas width=800 height=150></canvas>
<p>Iris keeps her answer. Linden changes the question. Watch the argument move from a colour to a number or a destination.</p>
<label>What did Linden ask?</label><select id=q></select>
<label>What did Iris say?</label><select id=r></select><pre id=o></pre>
<p>Try “Actually green” after the colour question, then “I meant the stems”. The first adds a choice. The second disputes the subject. A Schnock expression can remain unresolved.</p>
<h2>One chance or two?</h2>
<p>Five interpretations remain, numbered 0, 1, 2, 4 and 6. With one question Iris can isolate one meaning. With two she starts with a more balanced split.</p>
<label>Questions left <input type=range min=0 max=3 value=1 id=k><output id=n></output></label><pre id=p></pre>
<h2>Red, revisited</h2><p>Round 040 isolated reader returned LEGACY for “red”. Try the same reply above. A name can now fill a pending colour slot.</p>
<small>Scripted scenes and precomputed interpreter previews. No scientific estimates. Run Studio for live local input.</small>
<script>const [rows,replies,plans]=DATA;
rows.forEach(x=>q.add(new Option(x[0])));replies.forEach(x=>r.add(new Option(x)));
function paint(){o.textContent=rows[q.selectedIndex][1][r.selectedIndex];p.textContent=plans[k.value];n.textContent=k.value;
let c=document.querySelector('canvas').getContext('2d');c.clearRect(0,0,800,150);
for(let j=0;j<2;j++)for(let i=0;i<144;i++){let a=i*2.39996+j,d=5.5*Math.sqrt(i);c.fillStyle=j?'#74d6bb':'#faac77';c.beginPath();c.arc(180+440*j+d*Math.cos(a),75+d*Math.sin(a),2+i/100,0,7);c.fill()}
c.strokeStyle='#fff4db';c.beginPath();for(let x=250;x<550;x++)c.lineTo(x,75+20*Math.sin(x*.05+r.selectedIndex)*Math.sin((x-250)*Math.PI/300));c.stroke()}
q.onchange=r.onchange=k.oninput=paint;paint()</script>""".replace(
        "LEGACY", legacy
    ).replace("DATA", json.dumps([rows, examples, plans]))


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "Studio":
        studio()
    else:
        Path("target").mkdir(exist_ok=True)
        Path("target/XXXVI.html").write_text(gallery(), encoding="utf8")
