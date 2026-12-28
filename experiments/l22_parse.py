"""Translate text only. Branch and operator decisions shared by the rule and field arms."""
import re
from language import LEX,VOC,require
from l21_semantics import LINK,ALIASES,deterministic,compile_chain

FIELD="(color|shape|material|size)"


def translate(q,heads=None):
    require(type(q)==str and 0<len(q)<=384,"input")
    t=" ".join(q.lower().rstrip("?. ").split())
    p=[]
    scores=[]
    def put(op,*args,value=None):
        p.append((op,list(args),[] if value is None else [value]))
        return len(p)-1
    def attrs(phrase):
        if heads:
            v,c=heads.fields([phrase])
            scores.append(float(min(a[0] for a in c[1:])))
            return {k:str(x[0]) for k,x in zip(("size","color","material","shape"),v[1:]) if x[0]}
        out={}
        for w in phrase.split():
            if w in "there is are a an any the of that which things thing objects object other else anything has have made on to in side it all both".split():
                continue
            w=w.removesuffix("s")
            w=ALIASES.get(w,w)
            require(w in VOC,"vocabulary")
            require(VOC[w] not in out,"binding")
            out[VOC[w]]=w
        return out
    def branch(phrase,root=None):
        parts=re.split(LINK,phrase)
        require(len(parts)<=7,"depth")
        node=put("scene") if root is None else root
        for i in reversed(range(0,len(parts),2)):
            if i<len(parts)-1:
                node=put("relate",put("unique",node),value=parts[i+1])
            for k,v in sorted(attrs(parts[i]).items()):
                node=put("filter_"+k,node,value=v)
        return node
    def query(field,phrase):
        return put("query_"+field,put("unique",branch(phrase)))
    def finish():
        return p,min(scores,default=1.)
    m=re.fullmatch(r"(not every|every|some|none of the) (.+?) (?:is|are) (.+)",t)
    if m:
        quant,a,b=m.groups()
        node=put("every" if "every" in quant else "some",branch(a),branch(b))
        if quant.startswith(("not","none")):put("not",node)
        return finish()
    m=re.fullmatch(r"(?:is the number of|are there) (.+?) (greater than|less than|more than|fewer than|the same as|equal to) (?:the number of )?(.+)",t)
    n=re.fullmatch(r"are there (more|fewer|less) (.+?) than (.+)",t)
    eq=re.fullmatch(r"are there the same number of (.+?) and (.+)",t)
    if m or n or eq:
        if m:a,op,b=m.groups()
        elif n:op,a,b=n.groups()
        else:
            a,b=eq.groups()
            op="equal"
        pred="less_than" if op.startswith(("less","fewer")) else "greater_than" if op.startswith(("more","greater")) else "equal_integer"
        put(pred,put("count",branch(a)),put("count",branch(b)))
        return finish()
    m=re.fullmatch(r"(?:does|is) (.+?) (?:have |made of )?the same "+FIELD+r" as (.+)",t)
    n=re.fullmatch(r"is the "+FIELD+r" of (.+?) (?:the )?same as (?:the \1 of )?(.+)",t)
    if m or n:
        if m:a,k,b=m.groups()
        else:k,a,b=n.groups()
        put("equal_"+k,query(k,a),query(k,b))
        return finish()
    top=re.match(r"(how many|count|are there|is there|what color is|what shape is|what material is|what size is|how big is) (.+)",t)
    if top:
        prefix,rest=top.groups()
        op="count" if prefix in ("how many","count") else "exist" if "there" in prefix else "size" if prefix=="how big is" else prefix.split()[1]
        same=re.fullmatch(r"(.*?) (?:that )?(?:has |have |is |are |of )?(?:the )?same "+FIELD+r" as (.+)",rest)
        join=re.fullmatch(r"(.+?) (?:that )?(?:are |is )?either (.+?) or (.+)",rest)
        if not join and " or " in rest:
            join=re.fullmatch(r"(.+?) (?:that )?(?:are|is) (.+?) or (.+)",rest)
        both=re.fullmatch(r"(.+?) (?:that )?(?:are |is )?(?:both )?((?:to |on |in )?(?:the )?(?:left|right|front|behind).+?) and (.+)",rest)
        if same:
            filters,k,ref=same.groups()
            base=put("same_"+k,put("unique",branch(ref)))
            node=branch(filters,base)
        elif join or both:
            filters,a,b=(join or both).groups()
            node=branch(filters,put("union" if join else "intersect",branch(a),branch(b)))
        elif " except " in rest:
            a,b=rest.split(" except ",1)
            node=put("difference",branch(a),branch(b))
        else:
            require(not re.search(r"\b(no|not|and|or|every|all|if|before|after|same|other|than)\b",rest),"scope")
            node=branch(rest)
        if op in LEX:put("query_"+op,put("unique",node))
        else:put(op,node)
        return finish()
    if heads:
        chain,confidence=heads(q)
        return compile_chain(chain),confidence
    return compile_chain(deterministic(q)),1.
