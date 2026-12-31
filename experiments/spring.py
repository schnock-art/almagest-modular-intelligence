"""Exhibition XXIII. Check deterministic evidence separately from local timing."""
import json
import re
import sys
import tempfile
from pathlib import Path

from r51 import ROOT,measure,audit_cell

DEST=ROOT/"docs/r51-gallery/index.html"


def panel(kind,n,arms):
    plan=((64,kind,n,4,16),arms)
    with tempfile.TemporaryDirectory() as private:
        folder=Path(private)
        data=measure(plan,folder)
        rows=audit_cell(plan,data,folder)
        for _,a,r in rows:
            if a!="blind" and (r["errors"] or r.get("illegal")):
                raise ValueError(a)
        return data,{a:r for _,a,r in rows}


def evidence():
    arms=["all","fixed","lru"]
    data,rows=panel("season",121,arms)
    restored,_=panel("restore",1,["blind","selective"])
    experience,_=panel("experience",64,["inaccessible","archived"])
    events={a:next(e for e in restored[a]["events"] if e["event"]=="dependency")
            for a in ("blind","selective")}
    return dict(angles=[r[0] for r in data["all"]["trace"]],
                routes=[data[a]["trace"][120][1] for a in arms],
                sizes=[rows[a]["peak_bytes"] for a in arms],
                disk=[rows[a]["extent"] for a in arms],
                ns=[rows[a]["wall"] for a in arms],
                edit=[events[a]["answers"][0] for a in ("blind","selective")],
                preserved=experience["inaccessible"]["answers"][:12],
                revision=experience["archived"]["revision"])


PAGE="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Garden That Remembered Spring · XXIII</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f7f1df;color:#243c32;font:16px/1.5 system-ui}
main{max-width:1260px;margin:auto;padding:3vw 5vw}header,nav{display:flex;gap:.65em;align-items:center;justify-content:space-between}
header,footer{font-size:.78rem;letter-spacing:.08em;padding:1em 0;border-bottom:1px solid #b2b7a5}
h1,h2{font:normal clamp(2.1rem,5vw,4.7rem)/1.08 Georgia;margin:.4em 0}h2{font-size:2rem}
article{display:grid;grid-template-columns:1.2fr 1fr;gap:4vw;align-items:center}svg{width:100%;display:block}
button{background:none;color:inherit;font:inherit;border:1px solid #617866;padding:.42em .92em;border-radius:2em;cursor:pointer}
button:hover,button:focus-visible,button[aria-pressed=true]{background:#214837;color:#f7f1df}
nav{justify-content:flex-start;flex-wrap:wrap}table{width:100%;border-collapse:collapse;font-size:.88rem}
td,th{padding:.5em .2em;border-bottom:1px solid #b2b7a5;text-align:right}td:first-child,th:first-child{text-align:left}
aside{font-family:monospace;background:#e4e6d4;padding:1em;line-height:1.7}footer{border:0;letter-spacing:0}
@media(max-width:780px){article{display:block}nav{font-size:.85rem}header{letter-spacing:0}}
</style><main>
<header><span>NODIAN FIELD STUDIES &nbsp; / &nbsp; XXIII</span><span>ALMAGEST · R5.1</span></header>
<h1>The Garden That Remembered Spring</h1>
<nav id="plates" aria-label="Seasons"></nav>
<article><svg id="garden" viewBox="-300 -300 600 600" role="img" aria-label="Twelve flower beds grown from computed bearings"></svg>
<section aria-live="polite"><h2 id="chapter"></h2><p id="copy"></p><aside id="receipt"></aside>
<h3>Three gardeners · 121 visits</h3>
<table><thead><tr><th>Strategy</th><th>Wall µs</th><th>Peak B</th><th>File B</th></tr></thead><tbody id="ledger"></tbody></table>
<p>Peak counts occupied resident slots and metadata. File bytes measure logical extent. Wall time includes storage and validation.</p>
</section></article>
<footer>Illustrative field study · seed 64 · one verified local measurement per strategy. The correction and lost experience are separate probes. These plates do not score the protected campaign. Art CC0 · Code MPL 2.0 · Text CC BY 4.0</footer>
<script>
const data=__DATA__;
const names=['Spring','Summer','Autumn','Winter','Return','A new stream','The lost note'];
const chapters=[
['The first bearing','Three gardeners solve the same weighted path and build a table of flower angles. Each of the twelve beds will have its own calibration.'],
['A change of work','Ten visits to a bed, then another commission. Four tables can still fit in the small garden.'],
['The first bed goes quiet','The archivist has packed the spring table into a 24-byte record. Another gardener has already released it. The largest garden keeps the expanded table.'],
['Waiting below ground','Other beds have displaced the first compact copy. The archive still contains its recipe. Winter is a change in demand for this bed.'],
['Spring returns','The first gardener looks up a table. The second reads a file and checks the graph again. The third solves the path from scratch. All three produce the same angle.'],
['A changed watercourse','In a separate restoration test one source changes. The old bearing is no longer licensed by the evidence. The selective reader rebuilds one of eight components.'],
['A flower without a notebook','Two origins can produce the same angular rule. A gardener can still draw every tested flower after losing the notebook. Reweighting the original observations requires information the rule discarded.']];
const el=id=>document.getElementById(id);
const actions=['reacquire','resident','compact','archive'];
const labels=['Keep all','Archive','Release'];
el('ledger').innerHTML=labels.map((a,i)=>'<tr><td>'+a+'</td><td>'+(data.ns[i]/1000).toFixed(1)+'</td><td>'+data.sizes[i]+'</td><td>'+data.disk[i]+'</td></tr>').join('');
function draw(k){
 Array.from(el('plates').children).forEach((b,i)=>b.setAttribute('aria-pressed',i===k));
 el('chapter').textContent=chapters[k][0];el('copy').textContent=chapters[k][1];
 const count=[1,4,7,10,12,8,12][k], color=['#eaa88b','#f6cd62','#dd774c','#bed7d7','#f5aeac','#9fcfc1','#edcc73'][k];
 let art='<circle r="280" fill="#163c34"/>';
 for(let i=0;i<12;i++){
  const a=k===6?data.preserved[i]:k===5&&!i?data.edit[1]:data.angles[k>=4&&!i?120:i*10];
  const active=i<count && !(i===0&&k>=2&&k<=3);
  art+='<g transform="rotate('+30*i+')"><title>Bed '+(i+1)+'</title><path d="M0 -22 Q-45 -96 0 -193" fill="none" stroke="#87ae85" stroke-width="2"/><path d="M-17 -117 Q-66 -157 -27 -156 Q-8 -144 -17 -117" fill="#729673"/><g transform="translate(0 -203) rotate('+a+')">';
  if(active){
   for(let p=0;p<9;p++)art+='<path transform="rotate('+p*40+')" d="M0 0 Q-19 -28 0 -45 Q21 -26 0 0" fill="'+color+'" opacity=".87" stroke="#fff2ce" stroke-width=".7"/>';
   art+='<circle r="10" fill="#c78038"/><path d="M0 0V-36" stroke="#7d3d25" stroke-width="2"/>';
  }else art+='<circle r="12" stroke="#ebdcad" fill="none" stroke-dasharray="3 3"/>';
  art+='</g></g>';
 }
 el('garden').innerHTML=art+'<circle r="42" fill="#f1dfac"/><text text-anchor="middle" y="6" font-family="Georgia" font-size="19" fill="#183f37">'+(k+1)+' / 7</text>';
 el('receipt').textContent=k===6?'Procedure only: 64 / 64 · revision unavailable. Archived observations: revised offset '+data.revision+'°':k===5?'Blind '+data.edit[0]+'° · corrected '+data.edit[1]+'° · 7 unaffected':k===4?data.routes.map(x=>actions[x]).join(' / ')+' · '+data.angles[120]+'°':'Visit '+(30*k+1)+' · bearing '+data.angles[30*k]+'°';
}
names.forEach((name,i)=>{const b=document.createElement('button');b.textContent=name;b.onclick=()=>draw(i);el('plates').appendChild(b)});draw(0);
</script></main></html>
"""


if __name__=="__main__":
    current=evidence()
    if "--check" in sys.argv:
        page=DEST.read_text(encoding="utf8")
        saved=json.loads(re.search(r"const data=(.*);",page).group(1))
        if len(saved["ns"])!=3 or any(type(x)!=int or x<=0 for x in saved["ns"]):
            raise ValueError("timing field")
        current["ns"]=saved["ns"]
        if page!=PAGE.replace("__DATA__",json.dumps(current,separators=(",",":"))):
            raise ValueError("gallery drift")
    else:
        DEST.parent.mkdir(exist_ok=True)
        DEST.write_text(PAGE.replace("__DATA__",json.dumps(current,separators=(",",":"))),encoding="utf8")
