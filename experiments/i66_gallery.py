# SPDX-License-Identifier: MPL-2.0
import json
from i66_life import lineage, course, sensor
from i6_audit import require


def verified_history(seed, d, p, scene="stable"):
    results, history = lineage(seed, d, scene, p, trace=True)
    archive = []
    for g, (row, (c, local, truth)) in enumerate(
        zip(history, course(seed, d, scene, 16))
    ):
        require(row["context"] == c and local == row["local"])
        require(all(a in archive for a in row["received"]))
        archive.extend(local)
        evidence = row["received"] + local
        for j, h in enumerate(row["best"]):
            allowed = [
                i
                for i in range(8)
                if all(
                    sensor(d, i, x) == y
                    for _, ctx, k, x, y in evidence
                    if ctx == c and k == j
                )
            ]
            require(
                h in allowed and sum(2**i for i in allowed) == row["alternatives"][j]
            )
            require(row["verified"][j] == (h == truth[j]))
        row["independent"] = [
            sum(
                all(sensor(d, i, x) == y for _, _, k, x, y in local if k == j)
                for i in range(8)
            )
            == 1
            for j in range(6)
        ]
        # Rebuild using remaining evidence alone, explicitly discarding inherited claims.
        row["without"] = [
            [
                next(
                    i
                    for i in range(8)
                    if all(
                        sensor(d, i, x) == y
                        for t, ctx, k, x, y in evidence
                        if ctx == c and k == j and t != removed
                    )
                )
                for j in range(6)
            ]
            for removed in range(g + 1)
        ]
    require(sum(r["wire"] for r in history[:-1]) == results[16]["bytes"])
    return history


def gallery(seed):
    data = {
        p: verified_history(seed, 0, p)
        for p in ["conclusion", "rich", "loss", "persistent", "archive"]
    }
    return PAGE.replace("PAYLOAD", json.dumps(data))


PAGE = r"""<!doctype html><meta charset=utf-8><title>XXXIV | The Garden of Many Lifetimes</title>
<style>body{background:#102f2a;color:#f8eed4;font:18px Georgia;max-width:980px;margin:5vh auto;padding:2em}
h1{font-weight:400;font-size:2.6em}select,input,button{padding:10px;background:#f8eed4;color:#123b31}
article{border-top:1px solid #bdad83;padding:1em 0}svg{width:100%;background:#173e37}
small{color:#dfbe79}pre{white-space:pre-wrap;font:15px monospace}</style>
<small>THE NODIAN EXHIBITIONS &nbsp; / &nbsp; XXXIV</small><h1>The Garden of Many Lifetimes</h1>
<p>Six plants, two readings per lifetime. Each petal count encodes one proposed rule plus one.
Gold marks a fully verified rule. Coral marks an error. The first registered block supplies every history.</p>
<select id="arm"></select> <input type=range min=1 max=16 value=1 id="age">
<select id="remove"></select>
<svg id="garden" viewBox="0 0 960 215"></svg><article id="detail"></article>
<p>Removal refits the displayed receipts from scratch without inherited conclusions.
This is a local sensitivity check. It cannot change earlier observations or recover discarded records.</p>
<script>
const data=PAYLOAD, el=id=>document.getElementById(id);
for(let p of Object.keys(data))el('arm').add(new Option(p,p))
function draw(){
let p=el('arm').value,g=+el('age').value-1,r=data[p][g],menu=el('remove'),prev=menu.value;
menu.innerHTML='<option value="">Original history</option>';
for(let i=0;i<=g;i++)menu.add(new Option('Omit lifetime '+(i+1),i))
if(prev!=='' && +prev<=g)menu.value=prev;
let altered=menu.value!=='',rules=altered?r.without[+menu.value]:r.best;
el('garden').innerHTML=rules.map((h,j)=>{
let color=altered?'#b3c8e8':r.verified[j]?'#efc46e':'#e58473';
return '<g transform="translate('+(80+j*160)+' 85)"><path stroke="#86a77c" d="M0 0 Q20 70 0 95" fill="none"/>'+
Array.from({length:h+1},(_,i)=>'<ellipse cy="-31" rx="12" ry="28" fill="'+color+'" transform="rotate('+360*i/(h+1)+')"/>').join('')+
'<circle r="12" fill="#fff2cc"/><text y="115" fill="white" text-anchor="middle">'+(j+1)+' / '+h+'</text></g>'}).join('');
let fmt=a=>a.map(([t,c,j,x,y])=>'Lifetime '+(t+1)+' | plant '+(j+1)+' | probe '+x+' gave '+y).join('\n')||'None';
el('detail').innerHTML='<h2>'+r.name+' / lifetime '+(g+1)+'</h2><pre>Original history\nIncoming rules   '+r.old.join(' ')+'\nRevised rules    '+r.best.join(' ')+'\nAlternatives     '+r.alternatives.map(x=>x.toString(2).split('1').length-1).join(' ')+'\nChallenged plants   '+(r.challenge.map(x=>x+1).join(', ')||'none')+'\nVerified plants   '+r.verified.filter(Boolean).length+' / 6\nUnique from local readings alone   '+r.independent.filter(Boolean).length+' / 6\nOutgoing packet   '+(g===15?'terminal':r.wire+' bytes')+' | cumulative work '+r.work+' units\n\nLocal readings\n'+fmt(r.local)+'\n\nSurviving inherited observations\n'+fmt(r.received)+'</pre>';
}
document.oninput=draw;draw()</script>"""
