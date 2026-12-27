"""Bounded chain frontend. Programs are validated by the frozen graph evaluator."""
import re
from language import LEX,VOC,ALIAS,REL,plan
from l_open import FIELDS
from l_graph import graph

LINK=r"\b(?:(?:to|on|in) (?:the )?)?(left|right|front|behind)(?: side)?(?: of)?\b"
ALIASES={**ALIAS,"box":"cube","orb":"sphere","crimson":"red","azure":"blue",
         "miniature":"small","huge":"large","glossy":"metal","dull":"rubber"}
GOALS=["count","exist",*FIELDS]
SORT={"count":"integer","exist":"truth",**{k:k for k in FIELDS}}


def split(q):
    if type(q)!=str or not 1<=len(q)<=384:
        raise ValueError("budget")
    t=q.lower().strip(" ?.").replace("ahead of","in front of").replace("to the rear of","behind")
    parts=re.split(LINK,t)
    if len(parts)>7:
        raise ValueError("depth")
    if len(parts)==3 and parts[-1].strip()=="it" and ";" in parts[0]:
        parts[2],parts[0]=parts[0].split(";",1)
    return parts[::2],parts[1::2]


def guard(q):
    if re.search(r"\b(not|no|all|every|none|except|or|and|than|least|most|before|after|between|if|other|same|different|yesterday|tomorrow)\b",q.lower()):
        raise ValueError("scope")


def deterministic(q):
    guard(q)
    phrases,relations=split(q)
    t=phrases[0]
    if re.search(r"\b(count|many|number|tally|total|quantity|numerous)\b",t):
        op="count"
    elif re.search(r"\b(any|are there|is there|exists?|see|find|anything|something|presence|one|does)\b",t):
        op="exist"
    else:
        op=next((k for k in FIELDS if re.search(r"\b"+k+r"\b",t)),None)
        if not op:
            raise ValueError("goal")
    entities=[]
    for phrase in phrases:
        a={}
        for token in re.findall("[a-z]+",phrase):
            w=token.removesuffix("s")
            w=ALIASES.get(w,w)
            if w in VOC:
                if VOC[w] in a:
                    raise ValueError("binding")
                a[VOC[w]]=w
        if not a and not re.search(r"\b(objects?|things?|items?|shapes?)\b",phrase):
            raise ValueError("incomplete")
        entities.append(a)
    return op,entities,relations


def compile_chain(chain):
    op,entities,links=chain
    if op not in SORT or not 1<=len(entities)<=4 or len(links)+1!=len(entities):
        raise ValueError("chain")
    steps=[("scene",[],[])]
    def add(name,*args):
        steps.append((name,[len(steps)-1],list(args)))
    for i in reversed(range(len(entities))):
        if i<len(links):
            if links[i] not in REL:
                raise ValueError("direction")
            add("unique")
            add("relate",links[i])
        for k,v in sorted(entities[i].items()):
            if k not in LEX or v not in LEX[k]:
                raise ValueError("binding")
            add("filter_"+k,v)
    if op in FIELDS:
        add("unique")
        add("query_"+op)
    else:
        add(op)
    return steps


def from_goal(g):
    if not g:
        raise ValueError("unsupported")
    return g["op"],[g["target"]]+([g["reference"]] if g["relation"] else []),[g["relation"]] if g["relation"] else []


def canonical(p):
    # Adjacent attribute filters commute. Preserve dependency edges and scope.
    out=[]
    pending=[]
    for i,(op,refs,params) in enumerate(p):
        if op.startswith("filter_") and refs==[i-1]:
            pending.append([op,list(params)])
        else:
            out.extend(sorted(pending))
            pending=[]
            out.append([op,list(refs),list(params)])
    return out+sorted(pending)


def execute(chain,scene):
    p=compile_chain(chain)
    return graph(p,scene,SORT[chain[0]])


def route(mode,q,det,learn):
    if mode=="rules":
        return det(),1.
    if mode=="fallback":
        try:
            return det(),1.
        except ValueError:
            return learn()
    v,p=learn()
    if mode=="heads":
        return v,p
    if mode=="confidence" and p>=.80:
        return v,p
    d=det()
    if mode=="agreement" and d!=v:
        raise ValueError("disagree")
    if mode=="resolve" and d!=v:
        if d[1:]!=v[1:]:
            raise ValueError("binding")
        return (v if p>=.9 else d),p
    return d,p
