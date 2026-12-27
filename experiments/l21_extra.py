"""Post-hoc ledger details. No parameter updates."""
import json
import sys
from collections import Counter
import numpy as np
from m314_store import read,atomic,encode,BASE
from l21 import identity,BEST
from l21_eval import ceiling,complexity


def extra(path):
    key=identity()
    ext,stress,amb=read(path/"panel",key)
    output=dict(texts=[len({c["q"] for c in pop}) for pop in (ext,stress)])
    rng=np.random.default_rng(5421)
    def interval(a):
        return np.quantile(a,[.025,.975]).tolist()
    ix=rng.integers(128,size=(20000,128))
    values=np.array([[int(c["hidden"]<j) for j in (1,4)] for c in amb])[ix].mean(1)
    output["candidate"]=[interval(values[:,i]) for i in (0,1)]
    output["candidate"].append(interval(values[:,1]-values[:,0]))
    output["families"]={}
    masks=np.array([ceiling(c["p"]) for c in ext])
    fam=np.array([c["family"] for c in ext])
    for f in np.unique(fam):
        output["families"][int(f)]=[int(sum(fam==f)),int(sum(masks&(fam==f)))]
    for k in ("legacy","frozen17","rules",BEST,"fallback","confidence","agreement","resolve"):
        rows=read(path/("rows-"+k),key)[0]
        z=np.array([r[:3] for r in rows])
        support=Counter()
        for c,r in zip(ext,rows):
            if not r[0]:
                if not ceiling(c["p"]):
                    support["outside_chain"]+=1
                else:
                    support[r[5]]+=1
        x=z[len(ext):,0].reshape(256,2,3)
        paired=x.all(1).sum(0)
        sizes=Counter()
        for c,r in zip(ext,rows):
            words,n,rel,filters,d,b,refs,ops,volume=complexity(c)
            key2=("short" if words<=15 else "long", "shallow" if rel<2 else "deep")
            sizes["-".join(key2)+"-n"]+=1
            sizes["-".join(key2)+"-hits"]+=r[0]
        held=np.array([c["family"]>=4 for c in stress]).reshape(512,3)[:,0]
        depth=z[len(ext):,0].reshape(512,3)[held]
        agreement=(depth[:,0]==depth[:,2]).sum()
        cf=np.array([[r[-1],int(r[7]>0),r[1]] for r in rows[len(ext):]]).reshape(16*16,2,3,3)
        strata=cf.reshape(16,16,2,3,3).sum(axis=(0,2,3))
        sampled=strata[rng.integers(16,size=(20000,16))].sum(1)
        output[k]=dict(ceiling_errors=support,length=sizes,paired=paired.tolist(),same_class=int(agreement),
             probes=cf.sum(axis=(0,1,2)).tolist(),falsified_interval=interval(sampled[:,0]/np.maximum(1,sampled[:,2])))
    atomic(path/"extras.json",encode(output))
    for k in ("candidate",BEST,"fallback"):
        print(k,output[k])


if __name__=="__main__":
    extra(BASE/"l21"/sys.argv[1])
