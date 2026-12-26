"""Independent standard-library reduction of A2 measurements, frozen run 1."""
import csv
import json
import math
import sys
from statistics import median as med
from pathlib import Path

TASKS = ("selected","warmer","joint")
ROUTES = ("fixed","fresh","reuse","text")
STAGES = ("compile","adapt","bind","execute","rebuild","encode","parse","present")
UNKNOWN = dict(selected=3,warmer=3,joint=4)
# Numerically and spatially correct evidence with a definite answer, out of
# all 11 admitted (or 12 rendered). Count errors even on coincident answers.
CORRECT = dict(selected=7,warmer=7,joint=6)


def reduce_blocks(blocks):
    cells={(q,m,s):[] for q in TASKS for m in ROUTES+STAGES
           for s in ([False,True] if m in ROUTES else [False])}
    total={(q,m):[] for q in TASKS for m in ROUTES}
    if len(blocks)!=12:
        raise ValueError("blocks")
    for rows,(acq,low,high,outer) in blocks:
        if len(rows)!=len(cells) or {tuple(r[:3]) for r in rows}!=set(cells):
            raise ValueError("cells")
        if (len(outer)!=len(total) or {tuple(r[:2]) for r in outer}!=set(total)
                or acq<=0 or not 0<low<high):
            raise ValueError("acquisition")
        for q,m,s,n,t,u,length,tpl,bound,lo,hi,window,rss in rows:
            if not (0<t<=window and n>0 and n%11==0 and 0<lo<hi and min(rss,tpl,bound,length)>0):
                raise ValueError("counter")
            if u!=(UNKNOWN[q]*n//11 if s else 0):
                raise ValueError("unknown count")
            cells[q,m,s].append((t/n,(hi-lo)*3.6e-9/n,window/t,rss))
        for q,m,t,lo,hi in outer:
            if t<=0 or not 0<lo<=hi:
                raise ValueError("outer")
            total[q,m].append(((t+acq)/12,(hi-lo+high-low)*3.6e-9/12,acq/12,t/12))
    return cells,total


def savings(a,b):
    values=sorted(100*(1-x[0]/y[0]) for x,y in zip(a,b,strict=True))
    return med(values),values[2],values[9]


def report(cells,total):
    writer=csv.writer(sys.stdout,lineterminator="\n")
    def row(*values):
        writer.writerow([f"{x:.7g}" if isinstance(x,float) else x for x in values])
    row("task","mode","scope","ns","per_s","J_item","ns_correct_definite","J_correct_definite",
        "saving_vs","pct","low","high","outer_ratio","rss_max","acquisition_ns","bridge_ns")
    for (q,m,s),v in sorted(cells.items()):
        t,e,ratio,rss=zip(*v)
        ref={"reuse":"fresh","fresh":"text"}.get(m)
        comp=savings(v,cells[q,ref,s]) if ref else ("","","")
        factor=11/CORRECT[q] if s else 1
        row(q,m,"stream" if s else "repeat",med(t),1e9/med(t),med(e),
            med(t)*factor if m in ROUTES else "",med(e)*factor if m in ROUTES else "",
            ref,*comp,med(ratio),max(rss),"","")
    for (q,m),v in sorted(total.items()):
        t,e,acq,bridge=zip(*v)
        row(q,m,"end_to_end",med(t),1e9/med(t),med(e),med(t)*12/CORRECT[q],
            med(e)*12/CORRECT[q],"","","","","","",med(acq),med(bridge))
    for q in TASKS:
        def cost(m):
            return med(r[0] for r in cells[q,m,False])
        saving=cost("fresh")-cost("reuse")
        print(q,"break-even",math.ceil(cost("compile")/saving) if saving>0 else None,file=sys.stderr)


if __name__=="__main__":
    data=json.loads(Path(sys.argv[1]).read_bytes())
    report(*reduce_blocks(data["blocks"]))
