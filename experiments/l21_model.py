"""Training without question panels. Export numeric arrays only."""
import io
import json
import random
import time
import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.linear_model import SGDClassifier
from l21_semantics import split,guard,FIELDS,LEX,GOALS,ALIASES
from m314_store import atomic,encode,digest

PREFIX={
 "count":["count","how many","give the number of","provide a tally of","what quantity of"],
 "exist":["are there any","can you see","is there a","does there exist a","find out if there is a"],
 **{k:["what "+k+" is the","which "+k+" is the","give the "+k+" of the",
       "describe the "+k+" of the","tell me the "+k+" of the"] for k in FIELDS}}
SEEDS=[17,43,79]


def data(seed,n,style):
    rng=random.Random(seed)
    rows=[]
    for i in range(n):
        op=GOALS[i%len(GOALS)]
        attrs=[rng.choice(["",*LEX[k]]) for k in FIELDS]
        if op in FIELDS:
            attrs[FIELDS.index(op)]=""
        pre=PREFIX[op]
        if style=="repeat":
            ix=0
        elif style=="dev":
            ix=4
        else:
            ix=rng.randrange(4)
        # consume identical randomness for the paired narrow and rich conditions
        if style in ("repeat","dev"):
            rng.randrange(4)
        words=[]
        for w in attrs:
            candidates=[w]+[a for a,b in ALIASES.items() if b==w]
            alt=rng.choice(candidates)
            if w:
                words.append(w if style=="repeat" else alt)
        if not attrs[-1]:
            words.append("object")
        rows.append((pre[ix]+" "+" ".join(words),[op,*attrs]))
    return rows


def vector(width):
    return HashingVectorizer(analyzer="char_wb",ngram_range=(2,4),alternate_sign=False,n_features=width)


def fit(rows,width,seed):
    x=vector(width).transform(q for q,t in rows)
    out=dict(width=np.array(width))
    for i in range(5):
        m=SGDClassifier(loss="log_loss",max_iter=24,tol=None,random_state=seed)
        m.fit(x,[t[i] for q,t in rows])
        for k,v in zip("wbc",(m.coef_,m.intercept_,m.classes_)):
            out[k+str(i)]=v
    return out


class Heads:
    def __init__(self,arrays):
        self.m=arrays
        self.vec=vector(int(arrays["width"]))

    def fields(self,phrases):
        x=self.vec.transform(phrases)
        vals=[]
        confidence=[]
        for i in map(str,range(5)):
            z=x@self.m["w"+i].T+self.m["b"+i]
            if z.shape[1]==1:
                z=np.column_stack([np.zeros(len(phrases)),z[:,0]])
            vals.append(self.m["c"+i][z.argmax(axis=1)])
            confidence.append(1/np.exp(z-z.max(axis=1,keepdims=True)).sum(1))
        return vals,confidence

    def __call__(self,q):
        guard(q)
        phrases,r=split(q)
        v,p=self.fields(phrases)
        a=[{k:str(xs[j]) for k,xs in zip(FIELDS,v[1:]) if xs[j]} for j in range(len(phrases))]
        return (str(v[0][0]),a,r),float(min(p[0][0],np.min(p[1:])))


def model(path):
    with np.load(path,allow_pickle=False) as f:
        return Heads(dict(f))


def build(path,width,style,seed,n=2400):
    start=time.perf_counter()
    rows=data(661,n,style)
    if style in ("active","random"):
        base=rows[:600]
        pool=rows[600:]
        if style=="active":
            h=Heads(fit(base,width,seed))
            v,p=h.fields([q for q,t in pool])
            ranked=sorted(range(len(pool)),key=lambda i:(list(col[i] for col in v)==pool[i][1],min(col[i] for col in p)))
        else:
            ranked=random.Random(seed).sample(range(len(pool)),len(pool))
        rows=base+[pool[i] for i in ranked[:600]]
    prep=time.perf_counter()-start
    arrays=fit(rows,width,seed)
    h=Heads(arrays)
    dev=data(1729,480,"dev")
    v,_=h.fields([q for q,t in dev])
    correct=sum(list(a)==t for a,(_,t) in zip(zip(*v),dev))
    buf=io.BytesIO()
    np.savez_compressed(buf,**arrays)
    atomic(path,buf.getvalue())
    return dict(seconds=time.perf_counter()-start,prep=prep,params=sum(v.size for k,v in arrays.items() if k[0] in "wb" and k!="width"),
                bytes=len(buf.getvalue()),sha=digest(buf.getvalue()),manifest=digest(encode(rows)),n=len(rows),
                dev=correct,unique=len(set(q for q,t in rows)),width=width,style=style,seed=seed)
