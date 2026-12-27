"""Post-registration controls, never scored as independent language families."""
import re
from fractions import Fraction
from language import require
from m314_store import digest,encode,BASE,read,atomic


def clarify(scene,choices,reply=None):
    """Observation-local clarification. A reply must name a displayed alternative."""
    require(choices and all(type(i)==int and 0<=i<len(scene["objects"]) for i in choices),"candidate")
    token=digest(encode([scene,choices]))
    ids=[scene["objects"][i]["id"] for i in choices]
    if reply is None:
        return dict(question="Which sphere ID?",options=ids,binding=token)
    require(type(reply)==dict and reply.get("binding")==token,"changed_context")
    require(type(reply.get("id"))==str and reply["id"] in ids,"clarify_again")
    return choices[ids.index(reply["id"])]


def probe(rows):
    verified=rejected=0
    for c in rows:
        ids=list(range(len(c["values"])))
        q=clarify(c["s"],ids)
        reply=dict(binding=q["binding"],id=q["options"][c["hidden"]])
        verified+=clarify(c["s"],ids,reply)==c["hidden"]
        for bad in [dict(reply,id=None),dict(reply,id="unknown"),dict(reply,binding="other"),dict(reply,id=q["options"][:2])]:
            try:
                clarify(c["s"],ids,bad)
            except ValueError:
                rejected+=1
    return dict(resolved=verified,rejected=rejected)


def control(q,s):
    # Small operator grammar for exploratory minimal pairs.
    m=re.fullmatch(r"(red|blue) (union|minus|intersection) (cubes|spheres)",q)
    if m:
        color,op,noun=m.groups()
        a={i for i,o in enumerate(s) if o["color"]==color}
        b={i for i,o in enumerate(s) if o["shape"]==noun[:-1]}
        return len({"minus":a-b,"intersection":a&b,"union":a|b}[op])
    m=re.fullmatch(r"(every|some|none|not all) (cube|sphere) is (red|blue)",q)
    if m:
        op,shape,color=m.groups()
        hits=[o["color"]==color for o in s if o["shape"]==shape]
        return {"every":all(hits),"some":any(hits),"none":not any(hits),"not all":not all(hits)}[op]
    m=re.fullmatch(r"([0-9]{1,6}(?:\.[0-9]{1,2})?) (s|cm) (before|after|greater than|less than|at least|at most) ([0-9]{1,6}(?:\.[0-9]{1,2})?) (s|cm)",q)
    if m:
        a,u,op,b,v=m.groups()
        require(u==v and (op not in ("before","after") or u=="s"),"dimension")
        x,y=Fraction(a),Fraction(b)
        return {"before":x<y,"after":x>y,"greater than":x>y,"less than":x<y,
                "at least":x>=y,"at most":x<=y}[op]
    raise ValueError("unsupported")


if __name__=="__main__":
    from l21 import identity
    path=BASE/"l21/2"
    result=probe(read(path/"panel",identity())[2])
    print(result)
    atomic(path/"clarify.json",encode(result))
