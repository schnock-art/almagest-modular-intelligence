"""Recreate exhibition XXII locally from an exhibition-only worker seed."""
import json
import sys
from pathlib import Path
from m6 import ROOT, launch, rpc, check


def evidence():
    with launch() as worker:
        def call(kind, arm, n=1):
            q = dict(kind=kind, arm=arm, seed=64, n=n, cap=4)
            row = rpc(worker, q)
            if check(q, row)["errors"]:
                raise ValueError(kind)
            return row

        discovery = call("missing", "auto")
        recurring = call("recurring", "validated", 100)
        rare = call("rare", "validated", 100)
        revision = call("revision", "repair")
        edited = revision["records"][0]
        history = {a:call("school", a, 196) for a in ("repeated", "diverse")}
        worker.stdin.close()
    return dict(path=discovery["path"], angles=discovery["answers"][:180],
                original=recurring["state"][0][2], compiled=recurring["state"][0][3],
                bearings=recurring["answers"], exception=rare["answers"][-1],
                rejected=rare["rejects"], old=revision["initial"], new=edited["after"],
                dirty=edited["dirty"], hits={a:r["hits"]-r["prefix_hits"] for a,r in history.items()})


def render():
    return TEMPLATE.replace("__DATA__", json.dumps(evidence(), separators=(",", ":")))


TEMPLATE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Garden of Remembered Seasons · XXII</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#102523;color:#f6eedb;font:16px/1.55 system-ui}
main{max-width:1320px;margin:auto;padding:3vw 5vw}header,nav{display:flex;align-items:center;justify-content:space-between;gap:1em}
header{letter-spacing:.19em;font-size:.74rem;color:#bad6bd;padding-bottom:1.5em;border-bottom:1px solid #47645b}
article{display:grid;grid-template-columns:1.45fr 1fr;align-items:center;gap:4vw}
h1,h2{font:normal clamp(2.2rem,4.3vw,5rem)/1.02 Georgia;margin:.35em 0}h2{font-size:1.65rem;color:#e8bd78}
p{color:#d6e4d9}svg{width:100%;display:block}figure{margin:0}figcaption,footer{font-size:.83rem;color:#afd0bd}
button{background:transparent;color:inherit;border:1px solid #668b7d;border-radius:2em;padding:.65em 1.1em;cursor:pointer;font:inherit}
button:hover,button:focus-visible{color:#102523;background:#e8bd78}nav{margin:1.6em 0}
pre{font: .86rem/1.65 monospace;white-space:pre-wrap;overflow-wrap:anywhere;background:#0b1e1c;color:#bce1ca;padding:1em}
footer{border-top:1px solid #47645b;margin-top:2em;padding-top:1em}input{width:100%;accent-color:#e8bd78}
a{color:inherit}@media(max-width:760px){article{display:block}header{letter-spacing:.07em}h1{font-size:2.4rem}}
</style><main>
<header><span>THE NODIANS &nbsp; / &nbsp; XXII</span><span>ALMAGEST &nbsp; · &nbsp; M6 + R5</span></header>
<article><figure><svg viewBox="-320 -320 640 640" role="img" aria-label="A circular garden of twenty-four mathematically oriented flower beds" id="garden"></svg>
<figcaption>Each stem follows an AMI bearing. In the last two plates, rings represent roots, children and grandchildren. Coral marks the affected branch.</figcaption></figure>
<section><h1>The Garden of Remembered Seasons</h1>
<nav><button id="back">← Previous</button><span id="page"></span><button id="next">Next →</button></nav>
<div aria-live="polite"><h2 id="chapter"></h2><p id="story"></p><pre id="trace"></pre></div>
<label>Plate <input type="range" min="0" max="5" value="0" id="slider"></label>
</section></article>
<footer>Illustrative plates from separate synthetic commissions, seed 64. Positions and colours are curatorial choices. No performance claim. <a href="../m6.md">Field notes</a> · Art CC0 · Code MPL 2.0 · Text CC BY 4.0</footer>
<script>
const data=__DATA__;
const el=id=>document.getElementById(id);
const show=p=>p.map(x=>typeof x==='string'?x:'A('+x.A+')').join(' → ');
const chapters=[
['An unfamiliar bearing','The first commission asks for a reflection with a seasonal offset. A single registered operation cannot satisfy the three observations. Each gold point marks a requested angle.', '0° → 64°   11° → 53°   87° → 158°'],
['A second way around','The search finds an executable pair. The reflected stems obey the same rule at all 181 whole-degree inputs. A different unit would require a new check.',show(data.path)],
['A season of returns','A new commission obtains three offsets by solving weighted paths. By the third visit to a bed, the gardener can test a shorter procedure. Two histories also face a common examination.',show(data.original)+'\\n→ '+show(data.compiled)+'\\nExam hits / 100 · repeated '+data.hits.repeated+' · diverse '+data.hits.diverse],
['The flower at the boundary','Every hundredth observation lands on the protected edge. The unguarded rule loses a flower when it folds that bearing into the interior. The guarded version keeps the amber bloom at 180°.', 'Rejected shortcuts: '+data.rejected+'\\nProtected output: '+data.exception+'°'],
['The source changes','A new watercourse changes one root observation. Follow the coral stems outwards. Each child depends on its own sector and the next sector of the inner ring.', 'Original root 0: '+data.old[0]+'°\\nAffected nodes: '+data.dirty.flatMap((d,i)=>d?[i]:[]).join(', ')],
['The remembered garden','Only the affected branch is rebuilt. Returning to the previous plate shows the earlier observation. The other eighteen nodes survive this edit.',data.dirty.flatMap((d,i)=>d?[i+' · '+data.old[i]+'° → '+data.new[i]+'°']:[]).join('\\n')]];
function draw(k){
 k=(k+6)%6;el('slider').value=k;el('page').textContent=(k+1)+' / 6';
 ['chapter','story','trace'].forEach((name,i)=>el(name).textContent=chapters[k][i]);
 let art='<circle r="303" fill="#102e2a" stroke="#8fac8b"/>';
 for(let i=0;i<120;i++)art+='<path transform="rotate('+3*i+')" d="M0 -295v'+(i%5?4:10)+'" stroke="#8fac8b"/>';
 for(let r of [78,161,244])art+='<circle r="'+r+'" fill="none" stroke="#416a5e" stroke-dasharray="2 5"/>';
 for(let i=0;i<24;i++){
  const x=[0,11,87,...Array.from({length:21},(_,j)=>7*j+2)][i];
  const angle=[x,data.angles[x],data.bearings[i],i===0?data.exception:data.bearings[i],data.old[i],data.new[i]][k];
  const c=k>=4&&data.dirty[i]?'#ff9076':(k===0&&i<3||k===3&&!i?'#ffbe53':['#9cd1ad','#e3e8b1','#73b8b8'][i%3]);
  art+='<g transform="rotate('+45*(i%8)+') translate(0 '+(-78-83*Math.floor(i/8))+')"><title>Bed '+i+' · '+angle+'°</title>';
  art+='<g transform="rotate('+(angle-90)+')"><path d="M0 12 Q-9 -2 0 -29 M0 4 Q18 -9 13 1 Q6 7 0 4" fill="none" stroke="'+c+'"/><g transform="translate(0 -29)">';
  for(let j=0;j<8;j++) art+='<path transform="rotate('+45*j+')" d="M0 0 Q-9 -10 0 -21 Q9 -10 0 0" fill="'+c+'" fill-opacity=".72" stroke="'+c+'" stroke-width=".6"/>';
  art+='<circle r="5" fill="#f2c077" stroke="#14342f"/></g></g><circle r="2.5" fill="'+c+'"/></g>';
 }
 el('garden').innerHTML=art;
}
el('next').onclick=()=>draw(+el('slider').value+1);
el('back').onclick=()=>draw(+el('slider').value-1);
el('slider').oninput=e=>draw(+e.target.value);draw(0);
</script></main></html>
"""


if __name__=="__main__":
    destination = ROOT/"docs/m6-gallery/index.html"
    html = render()
    if "--check" in sys.argv:
        if destination.read_text(encoding="utf8") != html:
            raise ValueError("gallery drift")
    else:
        destination.parent.mkdir(exist_ok=True)
        destination.write_text(html, encoding="utf8")
