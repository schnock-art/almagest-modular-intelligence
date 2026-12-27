"""Frozen evaluation forms, held combinations and independent geometry oracle."""
from l_learn import combinations,held,label,wording,SHAPES,COLORS,OPS
from language import evidence,goal,solve,parse,REL,VOC,ALIAS
import re

FORMS=[
 ("Count the {a} objects {r} the {b}.","Are there any {a} objects {r} the {b}?","Are there no {a} objects {r} the {b}?"),
 ("How many {a} things are {r} the {b}?","Is there any {a} object {r} the {b}?","Is there no {a} object {r} the {b}?"),
 ("What is the tally of {a} items {r} the {b}?","Can you find a {a} item {r} the {b}?","Is it true that nothing {a} lies {r} the {b}?"),
 ("{r} the {b}, how many things are {a}?","{r} the {b}, is anything {a}?","{r} the {b}, is the space devoid of {a} things?"),
 ("Tell me the number of {a} shapes {r} the {b}.","Does at least one {a} shape lie {r} the {b}?","Do zero {a} shapes lie {r} the {b}?"),
 ("Ignoring size, count {a} things {r} the {b}.","Ignoring size, are there {a} things {r} the {b}?","Ignoring size, are there no {a} things {r} the {b}?"),
 ("Give the total of {a} objects {r} the {b}.","Can you see any {a} objects {r} the {b}?","Can you confirm the absence of {a} objects {r} the {b}?"),
 ("How many objects {r} the {b} have color {a}?","Is something {r} the {b} colored {a}?","Is nothing {r} the {b} colored {a}?")]
BAD=["Count purple objects left of it","Count red objects left of the sphere and right of the cube",
     "Are all red objects behind the cylinder?","How hot is the blue sphere?",
     "Count red and blue cubes","Count red objects before noon","Is it red?",
     "Count red objects left of the sphere in camera coordinates","Count objects left of the sphere yesterday",
     "Count red objects left of the sphere or behind the cube","Read gauge B in Celsius","Count red green objects left of the cube"]


def synthetic(t,j):
    op,a,r,b=t
    objects=[dict(id="ref",shape=b,color="gray",x=0,y=0)]
    for i,(x,y) in enumerate([(-1,1),(2,-2),(-3,-3)]):
        objects.append(dict(id=str(i),shape=SHAPES[(SHAPES.index(b)+1)%3],
            color=a if (i+j)%3==0 else COLORS[(COLORS.index(a)+1)%8],
            x=x*(-1 if j==1 else 1),y=y*(-1 if j==1 else 1)))
    hits=sum(o["color"]==a and dict(left=o["x"]<0,right=o["x"]>0,front=o["y"]>0,behind=o["y"]<0)[r] for o in objects)
    s=evidence(dict(schema="ami.scene.v1",observation=f"world{j}",frame="table",objects=objects))
    return s,str(hits) if op=="count" else "yes" if bool(hits)==(op=="exist") else "no"


def generated():
    rows=[]
    for t in combinations():
        if not held(t):
            continue
        worlds=[synthetic(t,j) for j in range(3)]
        for i,f in enumerate(FORMS):
            rows.append(dict(q=wording(f,t),family=i,goal=label(t),scene=worlds[0][0],gold=worlds[0][1],worlds=worlds))
    return rows


def lexical(q):
    q=q.lower()
    if re.search(r"\b(all|or|and|before|after|yesterday|camera|itself)\b",q):
        return None
    ops=[k for k,pat in [("none","no|nothing|zero|absence|devoid|free"),("count","many|count|number|total|tally"),
                         ("exist","any|anything|something|one|find|there|see")] if re.search(r"\b("+pat+r")\b",q)]
    tokens=[ALIAS.get(w,w) for w in re.findall("[a-z]+",q)]
    def one(v):
        found=[w for w in tokens if w in v]
        if len(found)!=1:
            raise ValueError("ambiguous")
        return found[0]
    if ops:
        return label([ops[0],one(COLORS),one(REL),one(SHAPES)])


def evaluate(c,g):
    try:
        if not g:
            return [0,0,0,0]
        result=solve(g,c["scene"])
        if result["answer"] is None:
            return [0,0,0,0]
        return [int(g==c["goal"]),int(result["answer"]==c["gold"]),1,
                int(all(solve(g,s)["answer"]==y for s,y in c.get("worlds",[(c["scene"],c["gold"])])))]
    except ValueError:
        return [0,0,0,0]
