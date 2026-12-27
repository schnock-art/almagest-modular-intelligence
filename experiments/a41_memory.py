"""Post-registration controls on frozen R4.1 archives. No online policy sees evaluation labels."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns as clock

import a3
from a4 import BIN
from a4_tasks import wire,episode
from a41_core import DOMAIN,bit,compatible
from a41_review import load
from m314_store import ROOT,BASE,encode,save,read,atomic,digest,exclusive


def pack(rows):
    # Two literal presence bits per rank. Additional representative pointers are archive offsets.
    masks=[0,0]
    for i,v in rows:
        masks[v]|=1<<i
    return b"".join(x.to_bytes(2,"little") for x in masks)


def unpack(data):
    return [(i,y) for y in (0,1) for i in range(13) if bit(int.from_bytes(data[2*y:2*y+2],"little"),i)]


def controls(r,table,channel):
    archive=r["results"][channel]["records"]
    future=[[i,bit(r["target"],i)] for i in r["future"]]
    out={}
    for policy in ("summary","linked","strategic","majority"):
        start=clock()
        if policy=="strategic":
            payload=bytes(2*i+y for i,y in r["results"][channel]["arms"]["strategic"]["kept"])
            samples=[divmod(v,2) for v in payload]
        elif policy=="majority":
            # A batch compressor with access to the full archive at encoding time.
            counts=Counter(tuple(row) for row in archive)
            payload=pack([(i,int(counts[i,1]>counts[i,0])) for i in range(13) if counts[i,1]!=counts[i,0]])
            samples=unpack(payload)
        else:
            payload=pack(archive)
            if policy=="linked":
                indices=sorted(range(len(archive)),key=lambda j:bit(r["old"],archive[j][0])==archive[j][1])[:2]
                payload+=bytes(indices)
            samples=unpack(payload)
        ids=compatible(table,samples+future)
        ns=clock()-start
        out[policy]=[len(payload),ids,ns]
    return out


def generations(r,table,fit,ledger):
    start=clock()
    events=[]
    def version(label,rows):
        stamp=clock()
        result=fit("fit",[rows,False])["record"]
        snapshot=dict(label=label,parent=events[-1]["digest"] if events else None,
                      status=result["status"],scope="ordinal",revision=1,roots=result["roots"],
                      ids=result["surviving"],failed=result["contradictions"],
                      support=result["train"],checks=result["validation"],excluded=result["excluded"],
                      classes=len(result["surviving"]),probe=result["investigate"],
                      observations=digest(encode(rows)))
        snapshot["digest"]=digest(encode(snapshot))
        snapshot["ns"]=clock()-stamp
        events.append(snapshot)
    def series(mask,prefix):
        return [episode(prefix+str(i),v,bool(bit(mask,i%13)),i>=13) for i,v in enumerate(DOMAIN*2)]
    old=series(r["old"],"old")
    new=series(r["target"],"new")
    version("established",old)
    # A separately adjudicated complete audit, then an externally declared change of regime.
    version("challenge",old+new[13:])
    version("supersede",new)
    version("rollback_old_scope",old)
    if [e["status"] for e in events]!=["validated","refuted","validated","validated"]:
        raise ValueError("revision")
    queries=[wire(v,"q"+str(i)) for i,v in enumerate(DOMAIN)]
    ledger.stdin.write(encode([new,queries])+b"\n")
    ledger.stdin.flush()
    results=json.loads(ledger.stdout.readline())
    expected=[bool(bit(r["target"],i)) for i in range(13)]
    if results[0]!=expected:
        raise ValueError("R4 transfer")
    return dict(events=events,elapsed=clock()-start,ledger=results[1:])


def study(path):
    blocks,(table,_),_,_,_=load(path)
    rows=[]
    with exclusive(BASE/"benchmark.lock"),subprocess.Popen([BIN],stdin=-1,stdout=-1) as w, \
            subprocess.Popen([ROOT/"target/release/a4-ledger.exe"],stdin=-1,stdout=-1) as ledger:
        for b in blocks:
            r=b["retain"]
            rows.append(dict(target=table.index(r["target"]),revision=generations(r,table,a3.rpc(w),ledger),
                clean=controls(r,table,"clean"),noisy=controls(r,table,"noisy")))
    report={}
    for chan in ("clean","noisy"):
        report[chan]={}
        for p in rows[0][chan]:
            records=[x[chan][p] for x in rows]
            report[chan][p]=dict(bytes=max(v[0] for v in records),
                right=sum(x[chan][p][1]==[x["target"]] for x in rows),
                wrong=sum(len(x[chan][p][1])==1 and x[chan][p][1]!=[x["target"]] for x in rows),
                ns=median(v[2] for v in records))
    report["elapsed"]=median(x["revision"]["elapsed"] for x in rows)
    report["ledger"]=[median(x["revision"]["ledger"][i] for x in rows) for i in range(1,5)]
    report["repairs"]=sum(x["revision"]["ledger"][-1] for x in rows)
    report["digest"]=save(path/"revision.local",digest((path/"manifest.json").read_bytes()),rows)
    atomic(path/"revision.json",encode(report))
    print(report)


if __name__=="__main__":
    path=BASE/"a41"/str(int(sys.argv[1]))
    if len(sys.argv)>2:
        rows=read(path/"revision.local",digest((path/"manifest.json").read_bytes()))
        print(json.dumps(rows[int(sys.argv[2])]["revision"],indent=2))
    else:
        study(path)
