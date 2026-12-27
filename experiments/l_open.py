"""Separate replication with sparse optional slots and independently held-out scenes."""
import json
import random
import re
import subprocess
import sys
from time import perf_counter_ns as now
from pathlib import Path
from language import LEX,parse,noun,goal,solve
from l_learn import SEEDS
from l_data import lift,rank
from m314_store import BASE,ROOT,encode,atomic,digest,read,save,signature,exclusive

PATH=BASE/"language/open1"
LINK=r"\b(?:to the |on the |in )?(left|right|behind|front)(?: side)?(?: of)?\b"
FIELDS=["size","color","material","shape"]


def sample():
    import b1
    b1.prepare("clevr")
    g=b1.groups("clevr","val")
    old=set()
    for tier in ("regression","milestone"):
        old.update(b1.choose("clevr",tier,b1.registry("clevr"),g,set())[0])
    for key,n in [(98410,192),("a4",256),("a41",320),("e42",80)]:
        old.update(sorted(g.keys()-old,key=lambda k:digest(encode(["clevr",key,k] if key==98410 else [key,k])))[:n])
    keys=sorted(g.keys()-old,key=rank)[417:1057]
    out=[]
    for i,k in enumerate(keys):
        for s,q in sorted(g[k],key=lambda x:rank(x[1]["question_index"])):
            p=b1.plan(q["program"])
            v=lift(p)
            if v and v["relation"] and v["op"] in ("count","exist"):
                out.append(dict(group=k,scene=dict(objects=s["objects"],relationships=s["relationships"]),
                                q=q["question"],family=q["question_family_index"],gold=q["answer"],goal=v,program=p))
                break
        if len(out)==64:
            break
    return out,i+1


def split(q):
    text=q.lower().rstrip("?. ")
    parts=re.split(LINK,text)
    if len(parts)!=3:
        raise ValueError("link")
    left,r,right=parts
    if right.strip()=="it" and ";" in left:
        right,left=left.split(";",1)
    return left,r,right


def rules(q):
    a,r,b=split(q)
    op="count" if re.search(r"\b(many|number|count)\b",a) else "exist"
    clean=lambda x:re.sub(r"\b(how|many|does|see|you|do|count|has|of|number|what|there|exists|exist|visible|side|to|on|it|at|least|one)\b"," ",x)
    return goal(op,noun(clean(a)),r,noun(clean(b)))


def training():
    rng=random.Random(423)
    examples=[]
    synonyms=dict(sphere="ball",cube="block",rubber="matte",metal="shiny",large="big",small="tiny")
    for i in range(2400):
        attrs=[rng.choice(["",*LEX[k]]) if rng.random()<.75 else "" for k in FIELDS]
        phrase=" ".join(synonyms.get(x,x) if rng.random()<.5 else x for x in attrs if x)
        if not attrs[-1]:
            phrase+=" "+rng.choice(["object","thing"])
        op=rng.choice(["count","exist"])
        prefix=rng.choice(["how many","count","what number of"]) if op=="count" else rng.choice(["is there a","are there any","do you see any"])
        examples.append((prefix+" "+phrase+("s" if rng.random()<.5 else ""),[op,*attrs]))
    return examples


def fit_predict(questions):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import SGDClassifier
    import psutil
    data=training()
    vector=TfidfVectorizer(analyzer="char_wb",ngram_range=(2,4))
    x=vector.fit_transform(a for a,b in data)
    pred={}
    for seed in SEEDS:
        t=now()
        models=[]
        for i in range(5):
            classifier=SGDClassifier(loss="log_loss",max_iter=24,tol=None,random_state=seed)
            models.append(classifier.fit(x,[b[i] for a,b in data]))
        elapsed=now()-t
        start=now()
        proposals=[]
        for q in questions:
            try:
                a,r,b=split(q)
                features=vector.transform([a,b])
                vals=[m.predict(features) for m in models]
                def attrs(j):
                    return {k:str(v[j]) for k,v in zip(FIELDS,vals[1:]) if v[j]}
                proposals.append(goal(str(vals[0][0]),attrs(0),r,attrs(1)))
            except ValueError:
                proposals.append(None)
        pred[seed]=dict(proposals=proposals,fit_ns=elapsed,predict_ns=now()-start,
                        params=sum(m.coef_.size+m.intercept_.size for m in models),peak=psutil.Process().memory_info().peak_wset)
    atomic(PATH/"pred",encode(pred))


def main():
    from e42_local import Meter
    from e42_review import resources
    from e42_audit import interpret
    from l_eval import evaluate
    import numpy as np
    key=digest(encode(signature(["experiments/l_open.py","experiments/l_data.py","experiments/language.py","docs/l-open-protocol.md"])))
    if not (PATH/"cases").exists():
        save(PATH/"cases",key,sample())
    cases,n=read(PATH/"cases",key)
    atomic(PATH/"questions",encode([c["q"] for c in cases]))
    if not (PATH/"window").exists():
        m=Meter()
        try:
            meta,_=m.observe(None,lambda:subprocess.run([ROOT/"target/l2-env/Scripts/python.exe",__file__,"fit"],check=True))
        finally:
            m.close()
        save(PATH/"window",key,[meta,digest((PATH/"pred").read_bytes())])
    meta,sha=read(PATH/"window",key)
    if digest((PATH/"pred").read_bytes())!=sha:
        raise ValueError("predictions")
    results=json.loads((PATH/"pred").read_bytes())
    arms={}
    totals={}
    for tag in ["grammar","lexical",*results]:
        values=[]
        for i,c in enumerate(cases):
            if interpret(c["scene"],c["program"])!=c["gold"]:
                raise ValueError("reference")
            try:
                g=results[tag]["proposals"][i] if tag in results else (parse if tag=="grammar" else rules)(c["q"])
            except ValueError:
                g=None
            values.append(evaluate(c,g)[:3])
        arms[tag]=np.array(values)
        totals[tag]=arms[tag].sum(0).tolist()
    for entry in results.values():
        del entry["proposals"]
    y=np.array(list(arms.values()))[:,:,0]
    rng=np.random.default_rng(812)
    fam=np.array([c["family"] for c in cases])
    unique=np.unique(fam)
    weights=(rng.choice(unique,(20000,len(unique)))[:,:,None]==fam).sum(1)
    a=weights@y.T/weights.sum(1)[:,None]
    delta=np.take_along_axis(a[:,2:],rng.integers(3,size=(20000,3)),1).mean(1)-a[:,:2].max(1)
    out=dict(key=key,n=len(cases),retired=n,totals=totals,seeds=results,clusters=len(unique),
             interval=np.quantile(delta,[.025,.975]).tolist(),window=resources([meta]),manifest=digest(encode(training())))
    print(out)
    atomic(PATH/"report.json",encode(out))


if __name__=="__main__":
    if sys.argv[1:]==["fit"]:
        fit_predict(json.loads((PATH/"questions").read_bytes()))
    else:
        with exclusive(PATH/"lock"):
            main()
