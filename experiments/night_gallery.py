# SPDX-License-Identifier: MPL-2.0
"""Scripted geometry plus development records. No external media or scripts."""

from night_world import Worker
from night_trial import trial
from lg4 import require
import json


def gallery(base):
    with Worker() as worker:
        traces = []
        for name, p, seed in [
            ("Cyclic symmetry", 2, 1),
            ("Disc colour", 2, 0),
            ("Hidden cause", 5, 2),
            ("Inherited rule", 11, 3),
        ]:
            r = trial(worker, seed, 0, p, 0)
            traces.append(
                dict(
                    case=name,
                    assessment=r["assessment"],
                    features=r["selected"],
                    nanoseconds=r["timing"]["directed"],
                    test=r["results"]["directed"][:3],
                )
            )
    require(traces[0]["features"] == [2] and traces[1]["features"] == [3])
    path = base / "XXXII.html"
    path.write_text(HTML.replace("RECORDS", json.dumps(traces)), encoding="utf8")
    print(path)


HTML = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>The Flower That Couldn't Be Explained</title>
<style>
body{margin:5vh auto;padding:0 5%;max-width:1000px;background:#10192c;color:#eee8d4;font:18px/1.5 Georgia}
h1{font-weight:400;font-size:clamp(32px,5vw,60px);line-height:1.1}small,output{color:#f9d783}
section{display:flex;flex-wrap:wrap;gap:2em}article{flex:1;min-width:260px}
svg{width:100%;background:#192642;border-radius:50%}label{display:block;padding:6px}
select,input{accent-color:#e8b765;padding:.5em}pre{white-space:pre-wrap;color:#b7dafa;font-size:14px}
</style><small>XXXII  /  THE NIGHT GARDEN</small>
<h1>The Flower That Couldn't Be Explained</h1>
<p>Iris leaves Linden a field note. Look for seven blue petals and a yellow disc.
One flower fits the note but fails the test. Iris has gone. What can Linden check?</p>
<section><article><svg viewBox="-145 -145 290 290" aria-label="Reference flower"></svg>
<h3>01 · Iris's example</h3>Its profile repeats after one seventh of a turn.</article>
<article><svg viewBox="-145 -145 290 290" aria-label="Editable flower"></svg>
<h3>02 · Linden's specimen</h3>
<label>Petals <input id=n type=range min=5 max=10 value=7></label>
<label>Radial displacement <input id=r type=range min=0 max=26 value=20></label>
<label><input type=checkbox id=b checked> Blue petals</label>
<label><input type=checkbox id=y checked> Yellow disc</label></article></section>
<output></output>
<h3>03 · A missing distinction</h3>
<p>Counting again and checking colour cannot separate matched examples.
Linden compares successive radii. A zero residual means the equally spaced petals
repeat. This illustrated rule adds symmetry to the note. Willow can check it locally.</p>
<h3>04 · What if the answer is different?</h3>
<select aria-label="Development trace"></select><pre></pre>
<p>Recorded development traces below the interactive illustration use a controlled
feature task. Feature 2 is the cyclic residual test, 3 the yellow disc.
Test counts give exact service, errors and abstentions. Identical observations
can still conceal opposite labels. No pixels were classified.</p>
<script>
const data=RECORDS,one=s=>document.querySelector(s),sel=one('select');
function paint(svg,count,delta,blue,yellow){
 let petals='',v=Array(count).fill(70);v[0]+=delta;
 v.forEach((radius,i)=>{petals+='<ellipse rx="21" ry="37" cy="-'+radius+'" transform="rotate('+360*i/count+')" fill="'+(blue?'#79adff':'#df8aaa')+'"/>'});
 svg.innerHTML=petals+'<circle r="31" fill="'+(yellow?'#fbd36d':'#e0e9fa')+'"/>';
 return Math.hypot(...v.map((x,i)=>x-v[(i+1)%count]))}
const [a,c]=document.querySelectorAll('svg');paint(a,7,0,true,true);
function update(){let n=+one('#n').value,b=one('#b').checked,y=one('#y').checked;
let residual=paint(c,n,+one('#r').value,b,y),ok=n===7&&b&&y;
one('output').textContent=n+' petals · inherited '+(ok?'accept':'reject')+' · residual '+residual.toFixed(2)+' px · revised '+(ok&&!residual?'accept':'reject')}
document.querySelectorAll('input').forEach(x=>x.oninput=update);update();
data.forEach((x,i)=>sel.add(new Option(x.case,i)));sel.onchange=()=>one('pre').textContent=JSON.stringify(data[sel.selectedIndex],null,2);sel.onchange()
</script>"""
