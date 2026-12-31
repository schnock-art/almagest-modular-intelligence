"""Nodian XXIV. Regenerate with release a45. No protected inputs."""
import json
import sys
from a45 import ROOT, measure, audit_cell
from a45_probes import histories, answer, retain, probes

DEST=ROOT/"docs/a45-gallery/index.html"


def evidence():
    plan=((9,"braid",64,4),["hierarchy","compiled"])
    data=measure(plan,None)
    rows=audit_cell(plan,data,None)
    if any(r["errors"] for _,_,r in rows) or not rows[0][2]["nested"]:
        raise ValueError("construction")
    x,y=histories(9)
    if retain(x,"structured",10,9)!=retain(y,"structured",10,9):
        raise ValueError("distinct retained bytes")
    r=data["hierarchy"]
    return dict(angles=r["answers"],rules=r["rules"],path=r["path"],
                origins=[list(h[996:998]) for h in (x,y)],
                revisions=[answer(h,"full","discarded",249) for h in (x,y)],
                bridges=probes(9)["bridge/inferred"]["values"][:10])


PAGE="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Garden Within the Garden · XXIV</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#15192a;color:#f8e7c6;font:16px/1.55 system-ui}
main{max-width:1260px;margin:auto;padding:3vw 5vw}header{font-size:.76rem;letter-spacing:.2em;border-bottom:1px solid #52657c;padding:1em 0}
h1,h2{font:normal clamp(2.2rem,5vw,4.7rem)/1.1 Georgia;margin:.4em 0}h2{font-size:2rem;color:#ffbc7c}
article{display:grid;grid-template-columns:1.3fr 1fr;align-items:center;gap:4vw}
svg{width:100%}button,select{font:inherit;border:1px solid #77959c;border-radius:2em;background:#19273b;color:inherit;padding:.45em 1em;margin:.25em}
button:focus,button:hover,button[aria-pressed=true]{background:#f5cd89;color:#182237}
aside{font:14px/1.6 monospace;color:#c1e6d1;overflow-wrap:anywhere;padding:1em;background:#0e1524}
footer{color:#adc1cb;font-size:.8em;margin:1em 0} @media(max-width:750px){article{display:block}}
</style><main><header>NODIAN EXHIBITION XXIV &nbsp; / &nbsp; ALMAGEST</header>
<h1>The Garden Within the Garden</h1>
<nav id="steps" aria-label="Construction level"></nav>
<article><svg id="art" viewBox="-300 -300 600 600" role="img" aria-label="Nested blue and amber garden"></svg>
<section aria-live="polite"><h2 id="title"></h2><p id="story"></p>
<label>Interpretation <select id="mode"><option>Geometry</option><option>Connections</option><option>Original evidence</option></select></label>
<p id="reading"></p><aside id="trace"></aside><p><button id="down">← Descend</button><button id="up">Ascend →</button></p>
<details><summary>Inspect the mined rules</summary><p>0 mirror · 1 add 10° · 2 paired reconstruction · 3 reconstruction. Each new rule calls two earlier entries in order.</p><aside id="rules"></aside></details>
</section></article><footer>Seed 9 · Exhibition only. AMI discovered angular subprocedures. The artist supplied the floral grouping and layout. The bridge and paired histories are separate finite probes. Art CC0 · Writing CC BY 4.0 · Code MPL 2.0.</footer></main>
<script>
const d=__DATA__;
const el=id=>document.getElementById(id);
const names=['Arc','Petal','Flower','Cluster','Garden','Twins'];
const stories=['A bearing sets the curve of an arc.','Two curves meet to enclose one petal.','Eight petals turn around one centre.','Five flowers share a centre of rotation.','Five clusters form the garden. Select a different interpretation to ask what survived.','Both records produce the same sum. Ask for the original evidence to see what the shared drawing conceals.'];
const colors=['#72cabd','#9bb9ed','#e6a2bc','#efbb75'];
let level=4;
function draw(n){
 level=Math.max(0,Math.min(5,n));
 Array.from(el('steps').children).forEach((b,i)=>b.setAttribute('aria-pressed',i===level));
 let count=0;
 function shape(k,i){
  const a=d.angles[i%64];
  if(k===0)return '<path d="M0 173 Q'+(110+a/2)+' -20 0 -201" stroke="#f7c98e" stroke-width="4" fill="none"/>';
  if(k===1){count++;return '<path d="M0 186 Q'+(90+a/2)+' -25 0 -200 Q-'+(90+a/2)+' -25 0 186" fill="'+colors[i%4]+'" fill-opacity=".8" stroke="#ffe7ba" stroke-width="3"/><path d="M0 180V-174" stroke="#ffe7ba" stroke-width="4"/>'}
  if(k===5)return [-1,1].map(x=>'<g transform="translate('+145*x+' 0) scale(.47)">'+shape(4,0)+'</g>').join('');
  let g='',m=k===2?8:5;
  for(let j=0;j<m;j++)g+='<g transform="rotate('+(j*360/m+a/4)+') translate(0 -146) scale('+(k===2?.64:.38)+')">'+shape(k-1,i*m+j)+'</g>';
  return g+'<circle r="'+(k===2?36:16)+'" fill="#f4c979"/>';
 }
 let svg=shape(level,0);
 const mode=el('mode').selectedIndex;
 if(mode===1)svg+='<path d="M-205 0L-90 -98L45 0L-90 98Z M45 0H205" fill="none" stroke="#fff2cb" stroke-width="5"/>'+[[-205,0],[-90,-98],[-90,98],[45,0],[205,0]].map(([x,y])=>'<circle cx="'+x+'" cy="'+y+'" r="12" fill="#ffab69"/>').join('');
 el('art').innerHTML=svg;el('title').textContent=names[level];el('story').textContent=stories[level];
 el('reading').textContent=['Visible petals · '+count,'Two paths merge before the final crossing. Removing that edge disconnects the destination. The inferred matcher accepted the basic bridge and '+(d.bridges[9]?'accepted':'rejected')+' its valid distractor variant.','History A · '+d.origins[0].join(' + ')+' = 180. History B · '+d.origins[1].join(' + ')+' = 180. Giving the second observation double weight yields '+d.revisions.join(' and ')+'. Both compact records must abstain.'][mode];
 el('trace').textContent='Initial angles · '+d.angles.slice(0,6).join('°  ')+'°  /  Plan · '+d.path.join(' ');
 }
 names.forEach((s,i)=>{const b=document.createElement('button');b.textContent=s;b.onclick=()=>draw(i);el('steps').appendChild(b)});
 el('rules').textContent=d.rules.map((p,i)=>(4+i)+' = '+p.join(' → ')).join('  /  ');
 el('mode').onchange=()=>draw(level);el('down').onclick=()=>draw(level-1);el('up').onclick=()=>draw(level+1);draw(level);
</script></html>
"""

if __name__=="__main__":
    html=PAGE.replace("__DATA__",json.dumps(evidence(),separators=(",",":")))
    if "--check" in sys.argv:
        if DEST.read_text(encoding="utf8")!=html:raise ValueError("gallery drift")
    else:
        DEST.parent.mkdir(exist_ok=True)
        DEST.write_text(html,encoding="utf8")
