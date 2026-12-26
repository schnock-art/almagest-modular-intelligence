"""Independent checks of raw endpoints, coverage, denominators and paired contrasts."""
import csv
from statistics import median
import sys

LEVELS = [22,40,60,98]
CAT = "build lookup candidates check plan execute template rebind".split()
VEC = "kernel hand convert validate fresh reuse".split()
NAMES = "instrument constraints fit clearance capacity risk integral anomaly panel bad-frame duplicate".split()
OPTIONS = "vec_add vec_sub dot cross euclidean angle project covariance correlation regression".split()
COUNTS = [0,1,7,10]


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_coverage(cells):
    need([c[0] for c in cells]==LEVELS,"levels")
    for i,(_,results,names) in enumerate(cells):
        need(names==OPTIONS[:COUNTS[i]],"candidates")
        need([x[0] for x in results]==NAMES,"tasks")
        for j,(name,result) in enumerate(results):
            if j<[1,2,3,9][i]:
                answer={"truth":"unknown" if name in ("instrument","anomaly") else "true"}
                if name=="integral":
                    answer={"rational":[1,3]}
                if name=="fit":
                    answer={"vector":[{"unit":"count","frame":0},[2.,3.]]}
                need(result=={"Ok":answer}, name)
            else:
                status="unsupported"
                if name=="duplicate" and i==3:
                    status="refused"
                if name=="bad-frame" and i>=2:
                    status="incompatible"
                need(result["Err"]["status"]==status,name)


def reduce_blocks(data):
    verify_coverage(data["coverage"])
    cells={(s,0,m):[] for s in LEVELS for m in CAT}
    cells.update({(98,n,m):[] for n in [3,1024] for m in VEC})
    allocations={tuple(a[:3]):a[3:] for a in data["allocations"]}
    need(set(cells)==set(allocations),"allocations")
    need(len(data["blocks"])==12,"blocks")
    for block in data["blocks"]:
        need(len(block)==len(cells) and {tuple(row[:3]) for row in block}==set(cells),"coverage")
        for size,width,mode,n,t,lo,hi,elapsed,rss,reserved,candidates in block:
            need(0<n<=4000000 and 0<t<=elapsed and 0<lo<hi and min(rss,reserved)>0,"meter")
            need(candidates==COUNTS[LEVELS.index(size)],"count")
            key=size,width,mode
            cells[key].append((t/n,(hi-lo)*3.6e-9/n,rss,reserved,candidates,elapsed/t))
    return cells,allocations


def ranks(values):
    v=sorted(values)
    return median(v),v[2],v[9]


def report(result):
    cells,allocations=result
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow("size width stage ns per_s J_item rss_max reserved candidates outer_ratio allocs alloc_bytes ref delta_ns pct low high".split())
    for key,values in sorted(cells.items()):
        s,w,m=key
        ref=(22,0,m) if not w else (s,w,"fresh" if m=="reuse" else "hand")
        times,joules,rss,storage,count,ratio=zip(*values)
        delta=[x[0]-y[0] for x,y in zip(values,cells[ref])]
        contrast=ranks([100*d/y[0] for d,y in zip(delta,cells[ref])])
        row=[s,w,m,median(times),1e9/median(times),median(joules),max(rss),storage[0],
             count[0],median(ratio),*(n/100 for n in allocations[key]),
             ref[2] if w else "22",median(delta),*contrast]
        writer.writerow(f"{x:.7g}" if isinstance(x,float) else x for x in row)
