# SPDX-License-Identifier: MPL-2.0
"""Development exhibition. Supplied geometry only."""

import json
from math import cos, sin, tau
from i6_plan import Worker, job
from i6_audit import audit, fires, value, cause
from lg4 import require
from o1_art import svg, mark, RED, GOLD, BLUE, INK, WHITE


def flower(x):
    scene = [mark("circle", [128, 128, 119], INK)]
    for i in range(15):
        t = i * tau / 15
        radius = 5 + x[i % 3]
        distance = 65 + x[3 + i % 5] * 3
        scene.append(
            mark(
                "circle",
                [128 + distance * cos(t), 128 + distance * sin(t), radius],
                [RED, GOLD, WHITE][i % 3],
            )
        )
    scene.extend(
        [mark("circle", [128, 128, 35], BLUE), mark("circle", [128, 128, 18], GOLD)]
    )
    return svg(scene).decode().replace("<svg ", '<svg viewBox="0 0 256 256" ')


def gallery(base):
    jobs = [
        job(38122, 0, p, 8, m, trace=True)
        for p in (9, 0, 7)
        for m in ("ami", "passive", "disagree")
    ]
    with Worker() as worker:
        rows = worker.run(jobs)
    for j, r in zip(jobs, rows, strict=True):
        audit(j, r)
        # Linden checks an inert copy against the second fold without Iris.
        lesson = json.loads(
            json.dumps(
                dict(
                    rule=r["rule"],
                    challenge=[
                        s for s in r["steps"] if s["predicted"] != s["independent"]
                    ],
                )
            )
        )
        r["linden"] = sum(
            value(0, s["x"], fires(lesson["rule"], s["x"])) == s["independent"]
            for s in r["witnesses"][16:]
        )
        require(r["linden"] == r["correct"])
        for s in r["steps"] + r["witnesses"]:
            s["art"] = flower(s["x"])
    custom = []
    for j in jobs[::3]:
        event = cause(j)
        grid = []
        for a in range(10):
            for b in range(10):
                x = [3, 5, 8, a, b, 4, 6, 2]
                grid.append(
                    dict(
                        x=x,
                        art=flower(x),
                        predicted=value(0, x, False),
                        independent=value(0, x, event(x)),
                    )
                )
        custom.append(grid)
    path = base / "XXXIII.html"
    path.write_text(
        HTML.replace("PAYLOAD", json.dumps([rows, custom])), encoding="utf8"
    )
    print(path)
    return rows


HTML = r"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>XXXIII · The Garden of Impossible Flowers</title>
<style>
body{background:#101f25;color:#f5eedc;max-width:980px;margin:5vh auto;padding:0 5%;font:18px/1.5 Georgia}
h1{font:normal clamp(34px,5vw,61px)/1.08 Georgia;margin:.35em 0}
small,output,b{color:#ffcb70}small{font:13px system-ui;letter-spacing:.13em}
select,button{font:inherit;padding:.35em .6em;background:#203943;color:inherit;border:1px solid #729292;border-radius:6px}
section{display:flex;align-items:center;gap:5%;flex-wrap:wrap;margin:1em 0;border-block:1px solid #486264;padding:1em 0}
article{flex:1;min-width:260px}svg{display:block;margin:auto;width:100%;height:auto;max-width:355px}
input{accent-color:#f2bc57;vertical-align:middle}pre{white-space:pre-wrap;color:#b6e1d8;font-size:14px}label{display:inline-block}
</style>
<small>EXHIBITION XXXIII &nbsp; / &nbsp; THE FIRST NODIAN LABORATORY</small>
<h1>The Garden of Impossible Flowers</h1>
<p>In the Schnockergarten, Iris inherits a rule for the Nachtblümchen. Its growth score is the sum of the squares of three petal sizes (the first three digits plus one). Five spacing controls seem irrelevant. Can a new Schnockel challenge the rule?</p>
<select id="world" aria-label="Garden"><option>Paired spacing</option><option>Stable garden</option><option>Sealed greenhouse</option></select>
<select id="policy" aria-label="Investigator"><option>Iris</option><option>Passive history</option><option>Disagreement testing</option></select>
<p id="historyText"></p>
<section><article id="picture"></article><article>
<select id="phase" aria-label="Phase"><option>Interventions</option><option>Validation</option><option>Linden’s checks</option></select>
<p><input id="index" type="range" min="1" aria-label="Observation"><output id="number"></output></p>
<button id="find">First discrepancy</button><pre id="receipt"></pre>
<b id="score"></b></article></section>
<p id="verdict"></p><details><summary>Inspect the revision and cost</summary><pre id="record"></pre></details>
<h2>Design a flower</h2>
<p>Change two spacing controls. These are separate, precomputed geometric examples. Their answers never enter the trial.</p>
<label>Spacing 1 <input id="a" type="range" min="0" max="9" value="3"></label>
<label>Spacing 2 <input id="b" type="range" min="0" max="9" value="4"></label>
<section><article id="preview"></article><article><pre id="answer"></pre></article></section>
<p>Local development exhibition · Supplied measurements, decorative radial geometry, no pixel inference. A finite test cannot rule out every hidden cause.</p>
<script>
const [rows,grids]=PAYLOAD, el=id=>document.getElementById(id), choice=id=>el(id).selectedIndex;
function show(){
 const w=choice('world'),r=rows[3*w+choice('policy')],h=rows[3*w+1],f=choice('phase');
 el('historyText').textContent='Passive history agreed on '+h.accurate+' of '+h.steps.length+' flowers. Compare the three investigation paths above.';
 const list=f?r.witnesses.slice(f===1?0:16,f===1?16:48):r.steps;
 el('index').max=list.length;
 const i=+el('index').value,s=list[i-1];
 el('number').textContent=i+' / '+list.length;
 el('picture').innerHTML=s.art;
 el('receipt').textContent='Selected by '+s.reason+'\nInputs '+s.x.join(' ')+'\nPredicted '+s.predicted+' · Sensor '+s.independent+'\nDifference '+(s.independent-s.predicted)+' · Surviving variants '+s.remaining;
 el('score').textContent='Validation '+r.validation+'/16 · Linden '+r.linden+'/32';
 el('verdict').textContent=w===2?'The switch is sealed. Accessible outcomes cannot distinguish hidden realities.':r.recovered?'The revision survived both folds. '+(r.rule.Equal?'When spacings 1 and 2 match, increase the first size by one before squaring.':'Inspect the retained condition below.'):r.validation===16?'The inherited rule survived the available tests.':'Independent checks found a gap. The proposed explanation is insufficient.';
 el('record').textContent=JSON.stringify({condition:r.rule,firstChallenge:r.encounter,expanded:r.expanded,ledger:r.ledger},null,2);
 const q=grids[w][10*Number(el('a').value)+Number(el('b').value)];
 el('preview').innerHTML=q.art;el('answer').textContent='Controls '+q.x.slice(3).join(' ')+'\nInherited '+q.predicted+' · Synthetic observation '+q.independent;
}
for(const k of ['world','policy','phase'])el(k).onchange=()=>{el('index').value=1;show()};
for(const k of ['a','b','index'])el(k).oninput=show;
el('find').onclick=()=>{el('phase').selectedIndex=0;show();el('index').value=rows[3*choice('world')+choice('policy')].encounter||1;show()};
el('index').value=1;show()
</script>"""
