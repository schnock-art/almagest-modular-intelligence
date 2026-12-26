"""Recompute A1 costs directly from block records."""
import sys
import json
from pathlib import Path
from statistics import median


def reduce_blocks(blocks):
    expected = {(d,a) for d in (0,4,16) for a in "plan direct reuse direct_fresh fresh".split()}
    if len(blocks)!=12:
        raise ValueError("block count")
    cells = {k:[] for k in expected}
    for block in blocks:
        if len(block)!=15 or {(r[0],r[1]) for r in block}!=expected:
            raise ValueError("coverage")
        for d,a,n,wall,lo,hi,outer,rss,sizes in block:
            if not (n==3000000 and 0<wall<=outer and 0<lo<hi and rss>0
                    and sizes==blocks[0][0][-1]):
                raise ValueError("invalid measurement")
            cells[d,a].append((wall/n,(hi-lo)*3.6e-9/n,rss,outer/wall))
    return cells


def report(cells):
    print("extra,mode,ns,per_s,gross_J_per_item,rss_max,outer_ratio,saving_pct,low,high")
    for (d,a),rows in sorted(cells.items()):
        times,joules,rss,ratio = zip(*rows)
        ref = cells[d,{"direct":"direct_fresh","reuse":"fresh"}.get(a,a)]
        savings = sorted(100*(1-x/y[0]) for x,y in zip(times,ref))
        fields = [median(times),1e9/median(times),median(joules),max(rss),median(ratio)]
        if a in ("direct","reuse"):
            fields.extend([median(savings),savings[2],savings[9]])
        print(d,a,*(f"{x:.7g}" for x in fields),sep=",",end="" if len(fields)==8 else ",,,")
        print()


if __name__=="__main__":
    data=json.loads(Path(sys.argv[1]).read_bytes())
    report(reduce_blocks(data["blocks"]))
