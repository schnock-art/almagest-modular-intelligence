"""One-time reconstruction from L2 recipe. Only historical inputs used."""
import io
import json
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import SGDClassifier
import l_open as old
from l_learn import SEEDS
from language import goal
from m314_store import digest,encode,atomic,BASE,ROOT,signature

DIR=BASE/"l21"
SOURCES=["experiments/"+n+".py" for n in ["l_open","l_learn","language","l_data","l_eval"]]


def restore(path):
    with np.load(path,allow_pickle=False) as f:
        v=TfidfVectorizer(analyzer="char_wb",ngram_range=(2,4),vocabulary=json.loads(str(f["vocab"])))
        v.idf_=f["idf"]
        models=[]
        for j in range(5):
            m=SGDClassifier(loss="log_loss")
            m.coef_,m.intercept_,m.classes_=[f[k+str(j)] for k in "wbc"]
            models.append(m)
    return v,models


def predict(model,q):
    try:
        a,r,b=old.split(q)
    except ValueError:
        return None
    vector,models=model
    features=vector.transform([a,b])
    vals=[m.predict(features) for m in models]
    def attrs(j):
        return {k:str(v[j]) for k,v in zip(old.FIELDS,vals[1:]) if v[j]}
    return goal(str(vals[0][0]),attrs(0),r,attrs(1))


def freeze():
    meta=json.loads((old.PATH/"report.json").read_bytes())
    data=old.training()
    assert digest(encode(data))==meta["manifest"]
    questions=json.loads((old.PATH/"questions").read_bytes())
    historic=json.loads((old.PATH/"pred").read_bytes())
    v=TfidfVectorizer(analyzer="char_wb",ngram_range=(2,4))
    x=v.fit_transform(a for a,b in data)
    receipt=dict(training=meta["manifest"],sources=signature(SOURCES),models={})
    for seed in SEEDS:
        path=DIR/f"original{seed}.npz"
        if not path.exists():
            arrays=dict(vocab=json.dumps({k:int(i) for k,i in v.vocabulary_.items()}),idf=v.idf_)
            for i in range(5):
                m=SGDClassifier(loss="log_loss",max_iter=24,tol=None,random_state=seed)
                m.fit(x,[b[i] for a,b in data])
                for k,a in zip("wbc",(m.coef_,m.intercept_,m.classes_)):
                    arrays[k+str(i)]=a
            blob=io.BytesIO()
            np.savez_compressed(blob,**arrays)
            atomic(path,blob.getvalue())
        model=restore(path)
        values=[predict(model,q) for q in questions]
        if values!=historic[str(seed)]["proposals"] or values!=[old.rules(q) for q in questions]:
            raise ValueError("frozen prediction drift")
        receipt["models"][seed]=dict(sha=digest(path.read_bytes()),predictions=digest(encode(values)),
            parameters=sum(m.coef_.size+m.intercept_.size for m in model[1]),n=len(values))
    atomic(DIR/"original.json",encode(receipt))
    print(receipt["models"])


if __name__=="__main__":
    freeze()
