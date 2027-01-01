# SPDX-License-Identifier: MPL-2.0
"""Exhibition XXVII. Generate only trusted plates and scripted controls."""

import json
import l5_data as d
from l5_model import infer


def exhibit(w, path):
    from ling_gallery import plate

    doc = d.scene("XXVII", 6)
    for j, (o, c) in enumerate(
        zip(doc["objects"], "red blue green red yellow blue".split())
    ):
        o.update(x=j, color=c)
    q = d.render(0, d.TRAIN[0])
    examples = [
        ("Familiar", q, 0),
        ("Passive", d.render(0, d.TRAIN[2]), 0),
        ("Paraphrase", d.render(0, d.DEV[0]), 0),
        ("Unfamiliar", "enumerate the red objects west of green", 0),
        ("Typo", d.typo(q), 0),
        ("Same total", d.render(4, d.TRAIN[0]), 4),
        ("Correction", q + " / correction: blue instead", 4),
        ("Ambiguity", "count red objects left of it", None),
        ("Exclusion", q + d.GUARDS[0], None),
        ("Unsupported", q + d.GUARDS[1], None),
        ("Withdrawal", q + d.GUARDS[3], None),
    ]
    cards = []
    for label, text, gold in examples:
        idx, goal, _ = infer(w, text, doc)
        native = d.baseline(text, False)
        result = d.execute(idx, doc, text)
        if label == "Ambiguity":
            result = "Clarify the anchor"
        if label == "Correction":
            result = "Hold for revised goal"
        truth = None
        flags = [False] * 4
        if gold is not None:
            (anchor, ids), truth = d.oracle(gold, doc)
            d.require(
                d.execute(gold, doc, d.render(gold, d.TRAIN[0])) == truth,
                "garden mismatch",
            )
            flags = [j in ids for j in (0, 1, 3, 5)]
        blob, read = plate(flags, 0)
        d.require(read == list(map(int, flags)), "readback")
        cards.append(
            dict(
                label=label,
                text=text,
                art=blob.decode() if isinstance(blob, bytes) else blob,
                details=dict(
                    native=d.GOALS[native] if native is not None else None,
                    learned=goal,
                    integrated=result or "Abstain",
                    scripted_reference=d.GOALS[gold] if gold is not None else None,
                    verified_count=truth,
                ),
            )
        )
    dest = path / "garden.html"
    dest.write_text(
        """<!doctype html><meta charset=utf-8><title>The Many Languages of a Garden</title>
<style>body{background:#f6f0df;color:#182947;max-width:950px;margin:6vh auto;padding:1rem;font:18px Georgia}h1{font-size:2.4em;font-weight:400}button{border:1px solid #937032;padding:9px;background:transparent;color:inherit;cursor:pointer}button.active{background:#182947;color:white}aside{float:left;margin-right:2em}pre{white-space:pre-wrap;font:14px/1.5 monospace}svg{width:100%;height:auto}</style>
<small>NODIAN EXHIBITION XXVII &nbsp; / &nbsp; SCRIPTED STUDY</small>
<h1>The Many Languages of a Garden</h1>
<p>Left to right &nbsp; 🔴 🔵 🟢 🔴 🟡 🔵 &nbsp; Green and yellow mark the gates.</p>
<nav></nav><h2></h2><aside><div></div>Reference bed · selected flowers<br>in crimson, others in blue.</aside><pre></pre>
<script>const cards="""
        + json.dumps(cards)
        + """;
const el=s=>document.querySelector(s);
for(const c of cards){const b=document.createElement('button');b.textContent=c.label;
b.onclick=()=>{document.querySelectorAll('button').forEach(x=>x.className='');b.className='active';
el('h2').textContent=c.text;el('div').innerHTML=c.art;
el('pre').textContent=Object.entries(c.details).map(([k,v])=>k+'  '+JSON.stringify(v)).join('\\n\\n')};
el('nav').append(b)}el('button').click()</script>""",
        encoding="utf8",
    )
    print(dest)
