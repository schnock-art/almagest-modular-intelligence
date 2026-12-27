"""Evaluator-owned sources. No training dependencies."""
from itertools import permutations
import random
import b1
from language import LEX,evidence
from l_data import rank
from m314_store import digest,encode,save,read

FORMS=[
 ("How many {x} objects are","Are there any {x} objects"),
 ("Count {x} things","Is there a {x} thing"),
 ("What number of {x} things are","Do you see any {x} things"),
 ("Count the {x} objects located","Does there exist a {x} object"),
 ("Give me a total for {x} objects","Can a {x} object be found"),
 ("Report how many items in {x} sit","Is anything {x} situated"),
 ("What's the tally for {x} items","Would I find a {x} item"),
 ("I wonder how many {x} things lie","I wonder if there is a {x} thing"),
 ("Tell me how numerous the {x} objects are","Is the presence of a {x} object confirmed"),
 ("Ignoring size, count the {x} objects","Ignoring size, are there {x} things"),
 ("What is the total number of {x} things","Could you see one {x} thing"),
 ("For objects that are {x}, how many stand","Can you spot something {x}"),
 ("I'd like a count of {x} objects","Is any object colored {x}"),
 ("How many objects colored {x} are positioned","Is a {x} object positioned"),
 ("What is the quantity of {x} items","Is at least one {x} item visible"),
 ("How many {x} objects, if any, are","Do any {x} objects lie")]


def external():
    b1.prepare("clevr")
    g=b1.groups("clevr","val")
    old=set()
    for tier in ("regression","milestone"):
        old.update(b1.choose("clevr",tier,b1.registry("clevr"),g,set())[0])
    for key,n in [(98410,192),("a4",256),("a41",320),("e42",80)]:
        old.update(sorted(g.keys()-old,key=lambda k:digest(encode(["clevr",key,k] if key==98410 else [key,k])))[:n])
    old.update(sorted(g.keys()-old,key=rank)[:703])
    if len(old)!=1839:
        raise ValueError("retirement")
    rows=[]
    for k in sorted(g.keys()-old,key=lambda v:digest(encode(["L21",v])))[:2048]:
        s,q=min(g[k],key=lambda pair:digest(encode(["L21",pair[1]["question_index"]])))
        rows.append(dict(group=k,family=q["question_family_index"],q=q["question"],gold=q["answer"],
                         s=dict(objects=s["objects"],relationships=s["relationships"]),p=b1.plan(q["program"])))
    return rows


def spatial():
    rows=[]
    colors=LEX["color"]
    for i in range(512):
        rng=random.Random(31104+i)
        # A different ordered landmark triple for every pair of (triple,goal).
        triple=list(permutations(colors,3))[i//2]
        a=rng.choice([c for c in colors if c not in triple])
        objs=[dict(id=str(j),color=c,shape=rng.choice(LEX["shape"]),x=j,y=0) for j,c in enumerate([*triple,a,a])]
        xs=rng.sample(range(5),5)
        ys=rng.sample(range(5),5)
        for j,o in enumerate(objs):
            o.update(x=xs[j],y=ys[j])
        scene=evidence(dict(schema="ami.scene.v1",observation=f"L21-{i}",frame="table",objects=objs))
        f=(i//2)%16
        op="exist" if i%2 else "count"
        links=[rng.choice(["left","right","behind","front"])]
        for j in (0,1):
            links.append(rng.choice(["left" if xs[j]<xs[j+1] else "right","front" if ys[j]>ys[j+1] else "behind"]))
        for d in (1,2,3):
            q=FORMS[f][i%2].format(x=a)
            p=[("scene",[],[])]
            for j in range(d):
                link=dict(left="left of",right="right of",behind="behind",front="in front of")[links[j]]
                q+=f" {link} the {triple[j]} object"
            for j in reversed(range(d)):
                n=len(p)
                p.extend([("filter_color",[n-1],[triple[j]]),("unique",[n],[]),("relate",[n+1],[links[j]])])
            p.extend([("filter_color",[len(p)-1],[a]),(op,[len(p)],[])])
            y=b1.execute(objs,scene["relationships"],p)
            if y is None:
                raise ValueError("broken reference")
            rows.append(dict(group=i,family=f,q=q+"?",s=scene,p=p,gold=y,depth=d))
    return rows


def ambiguous():
    rows=[]
    for i in range(128):
        rng=random.Random(20215+i)
        n=2+i%6
        coords=rng.sample(range(20),n+3)
        objs=[dict(id=str(j),shape="sphere" if j<n else "cube",color="gray" if j<n else "red",
                   x=x,y=j) for j,x in enumerate(coords)]
        s=evidence(dict(schema="ami.scene.v1",observation=f"A-{i}",frame="table",objects=objs))
        q=FORMS[(i//2)%16][i%2].format(x="red")+" left of the sphere?"
        v=[sum(x<ref for x in coords[n:]) for ref in coords[:n]]
        if i%2:
            v=list(map(bool,v))
        rows.append(dict(s=s,q=q,values=v,hidden=rng.randrange(n),
                         bad=q[:-1]+[" yesterday?"," or before noon?"," in the camera frame?"," if it doubles?"][i%4]))
    return rows


def seal(path,key):
    dest=path/"panel"
    if not dest.exists():
        save(dest,key,[external(),spatial(),ambiguous()])
    return read(dest,key,verify_only=True)
