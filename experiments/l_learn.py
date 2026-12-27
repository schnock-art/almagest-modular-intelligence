"""Local CPU study. No external panels, evaluator answers or saved memory in fitting."""
import itertools
import json
import random
import re
import sys
from time import perf_counter as clock
from pathlib import Path
from language import LEX,goal,REL,solve
from m314_store import encode,digest,atomic

OPS=["count","exist","none"]
SHAPES=LEX["shape"]
COLORS=LEX["color"]
SEEDS=[17,43,79]
TEMPLATES=[
 ("How many {a} objects are {r} the {b}?","Are there any {a} objects {r} the {b}?","Are there no {a} objects {r} the {b}?"),
 ("Count {a} things {r} the {b}.","Is there a {a} thing {r} the {b}?","Is there no {a} thing {r} the {b}?"),
 ("What number of {a} objects lie {r} the {b}?","Do you see any {a} things {r} the {b}?","Is the area {r} the {b} free of {a} objects?"),
 ("How many {a} things are located {r} the {b}?","Are there {a} things {r} the {b}?","Are there no {a} things {r} the {b}?")]


def label(t):
    op,a,r,b=t
    return goal(op,{"color":a},r,{"shape":b})


def wording(template,t):
    op,a,r,b=t
    return template[OPS.index(op)].format(a=a,b=b,r={"left":"left of","right":"right of","behind":"behind","front":"in front of"}[r])


def combinations():
    return list(itertools.product(OPS,COLORS,REL,SHAPES))


def held(t):
    return (COLORS.index(t[1])+list(REL).index(t[2])+SHAPES.index(t[3]))%4==0


def training():
    return [(wording(f,t),t) for t in combinations() if not held(t) for f in TEMPLATES[:3]]


def fit(path,seed,width,extra):
    import numpy as np
    from sklearn.linear_model import SGDClassifier
    from sklearn.feature_extraction.text import HashingVectorizer
    from sklearn.metrics import accuracy_score
    start=clock()
    data=training()+extra
    dev=[(wording(TEMPLATES[3],t),t) for t in combinations() if not held(t)]
    vec=HashingVectorizer(n_features=width,ngram_range=(1,2),alternate_sign=False)
    X=vec.transform(q for q,t in data)
    D=vec.transform(q for q,t in dev)
    prep=clock()-start
    out={}
    scores=[]
    for j in range(5):
        def labels(rows):
            return [t[j] if j<4 else "|".join(t) for q,t in rows]
        begin=clock()
        model=SGDClassifier(loss="log_loss",alpha=.0001,max_iter=24,tol=None,random_state=seed)
        model.fit(X,labels(data))
        duration=clock()-begin
        scores.append([accuracy_score(labels(dev),model.predict(D)),duration])
        out["w"+str(j)]=model.coef_.astype("float32")
        out["b"+str(j)]=model.intercept_.astype("float32")
        out["c"+str(j)]=model.classes_
    out["width"]=np.array(width)
    import io
    f=io.BytesIO()
    np.savez_compressed(f,**out)
    atomic(path,f.getvalue())
    return dict(seed=seed,width=width,examples=len(data),manifest=digest(encode(data)),sha=digest(f.getvalue()),
                prep=prep,dev_and_fit_s=scores,bytes=len(f.getvalue()),parameters=[int(out["w"+str(i)].size+out["b"+str(i)].size) for i in range(5)])


class Heads:
    def __init__(self,path,sha):
        import numpy as np
        from sklearn.feature_extraction.text import HashingVectorizer
        if digest(path.read_bytes())!=sha:
            raise ValueError("weights")
        with np.load(path,allow_pickle=False) as f:
            self.m=dict(f)
        self.vec=HashingVectorizer(n_features=int(self.m["width"]),ngram_range=(1,2),alternate_sign=False)

    def predict(self,questions,flat=False):
        import numpy as np
        x=self.vec.transform(questions)
        values=[]
        confidence=[]
        for j in ([4] if flat else range(4)):
            i=str(j)
            z=x@self.m["w"+i].T+self.m["b"+i]
            values.append(self.m["c"+i][z.argmax(axis=1)])
            confidence.append(1/np.exp(z-z.max(axis=1,keepdims=True)).sum(1))
        return [(label(t[0].split("|") if flat else list(map(str,t))),float(c))
                for t,c in zip(zip(*values),np.min(confidence,axis=0))]
