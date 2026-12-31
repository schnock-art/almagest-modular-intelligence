# SPDX-License-Identifier: MPL-2.0
"""Local meaning-only review. Never pass row metadata to the model."""
import json
import re
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from b22_review import MODELS, controls, corpus, prompt
from b2_store import key

ARMS = "exact normalized arithmetic frozen binary three few roles entail blind plain reverse repeat hybrid".split()
VALUES = ["same","different","unresolved"]
TASK = ("Compare meaning only under identical context. Ignore truth, feasibility, evidence of truth, "
        "permissions and whether you can execute it. Preserve roles, quantities, scope and exclusions. "
        "Same requires identical requested effects. Different means a changed requirement. "
        "Use unresolved for ambiguity. No reasoning or explanation. ")


def normalized(text):
    return " ".join(text.split())


def arithmetic(text):
    match=re.fullmatch(r"(Add|Multiply) (\d+) (and|by) (\d+)[.]?",text)
    if match and (match[1],match[3]) in (("Add","and"),("Multiply","by")):
        return match[1],sorted([int(match[2]),int(match[4])])


def deterministic(row,arm):
    a,b=row["text"],row["reference"]
    if not a or not b: return "unresolved"
    if arm=="exact": return "same" if a==b else "unresolved"
    if arm=="normalized": return "same" if normalized(a)==normalized(b) else "unresolved"
    x,y=arithmetic(a),arithmetic(b)
    if not x or not y: return "unresolved"
    return "same" if x==y else "different"


def question(row,arm):
    if arm=="frozen": return prompt(row,"direct")
    if arm=="blind": return prompt(row,"blind")
    a,b=row["text"],row["reference"]
    if arm=="reverse": a,b=b,a
    data=json.dumps(dict(first=a,second=b,context=row["context"]))
    task=TASK
    labels=VALUES
    if arm=="binary":
        labels=VALUES[:2]
        task=task.replace("Use unresolved for ambiguity.","Choose the closest label.")
    if arm=="few":
        task+="Examples: 'Do not move' and 'Stay still' same. 'Keep X' and 'Remove X' different. "
    if arm=="plain": return task+"Return only same, different or unresolved. "+data,None
    fields={}
    if arm=="roles":
        task+="Record each side's operation, entities, quantities, units, exclusions and constraints in short phrases. "
        fields={k:{"type":"string"} for k in ("first_roles","second_roles")}
    if arm=="entail":
        task+="Check each direction of entailment separately. "
        fields={k:{"type":"string","enum":["yes","no","unknown"]} for k in ("forward","backward")}
    else:
        fields["label"]={"type":"string","enum":labels}
    return task+data,dict(type="object",properties=fields,required=list(fields),additionalProperties=False)


def parse(raw,arm):
    if raw.get("done_reason")!="stop": return "unresolved"
    text=raw.get("response") or ""
    if arm=="plain":
        v=text.lower().strip().rstrip(".")
        return v if v in VALUES else "unresolved"
    try: obj=json.loads(text)
    except ValueError: return "unresolved"
    if not isinstance(obj,dict): return "unresolved"
    if arm=="frozen":
        return {"equivalent":"same","meaning changed":"different","contradictory":"different"}.get(obj.get("judgment"),"unresolved")
    if arm=="entail":
        pair=[obj.get(k) for k in ("forward","backward")]
        if "no" in pair: return "different"
        return "same" if pair==["yes","yes"] else "unresolved"
    return obj.get("label") if obj.get("label") in VALUES else "unresolved"


class Reviewer:
    def __init__(self,opts,db,stack,folder):
        self.opts,self.db,self.stack,self.folder=opts,db,stack,folder
        self.owner=None
        self.calls=0

    def infer(self,query,draw=0):
        from e42_local import payload,inventory,server,Meter
        model=self.opts.model
        pin=MODELS["models"][model]["digest"]
        body=payload(model,"gpu",query[0],192,fmt=query[1])
        body["options"]["seed"]=5522
        ident=key([pin,MODELS["version"],body,draw])
        hit=self.db.execute("select body from raw where id=?",(ident,)).fetchone()
        if hit: return json.loads(hit[0])
        if self.opts.offline or self.calls>=self.opts.calls: raise InterruptedError
        if self.owner is None:
            self.owner=self.stack.enter_context(server("gpu",self.folder/"server.log"))
            inv=inventory()
            if inv["version"]!=MODELS["version"] or inv["models"][model]["digest"]!=pin:
                raise ValueError("model drift")
            self.meter=Meter()
            self.stack.callback(self.meter.close)
        self.calls+=1
        raw=self.meter.infer(self.owner,body)
        if raw["model"]!=pin or not raw["vram"]: raise ValueError("placement")
        self.db.execute("insert into raw values(?,?)",(ident,json.dumps(raw)))
        self.db.commit()
        return raw

    def judge(self,r,arm):
        if not r["text"]: return "unresolved"
        if arm in ARMS[:3]: return deterministic(r,arm)
        if arm=="hybrid":
            for method in ("exact","arithmetic"):
                result=deterministic(r,method)
                if result!="unresolved": return result
            arm="three"
        raw=self.infer(question(r,arm),int(arm=="repeat"))
        if arm=="blind":
            if raw.get("done_reason")!="stop": return "unresolved"
            try: readings=json.loads(raw["response"])["readings"]
            except (TypeError,ValueError,KeyError): return "unresolved"
            if not readings: return "unresolved"
            raw=self.infer(question(dict(r,text=readings),"three"))
        return parse(raw,arm)


def panel(opts,reviewer):
    if opts.mode=="Audit":
        rows=corpus(opts.source,"AuditSample",5522)
    elif opts.mode=="Representative":
        rows=corpus(opts.source,"Representative",5522)
    elif opts.mode=="Development":
        rows=list(controls())
        for i,text in enumerate(["The moon is made of cheese.","Draw an invisible blue square."]):
            rows.append(dict(text=text,reference=text,gold="equivalent",group=20+i,context=None))
    else:
        rows=independent(opts)
    for index,r in enumerate(rows):
        for arm in ([opts.selected] if opts.mode=="Representative" else opts.arms):
            def evaluate():
                return dict(family=arm,group=key(r["group"]),gold=r.get("gold"),label=reviewer.judge(r,arm),
                            domain=r.get("domain",r.get("family","development")),protected=r.get("protected",False),
                            strata=r.get("strata",[]),exact=r["text"]==r["reference"])
            yield key([index,arm,r]),evaluate


def independent(opts):
    panels=json.loads(opts.panel.read_bytes())
    groups={}
    words={x["text"] for x in controls()}
    for name in ["Selection","Calibration","Heldout"]:
        for r in panels[name]:
            if not r["provenance"] or r["gold"] not in ("equivalent","meaning changed","ambiguous"):
                raise ValueError("reference")
            if groups.setdefault(str(r["group"]),name)!=name or r["text"] in words:
                raise ValueError("overlap")
            words.add(r["text"])
    return panels[opts.mode]


def metrics(rows):
    counts=Counter((r["gold"],r["label"]) for r in rows)
    rates=[]
    for gold,label in [("equivalent","same"),("meaning changed","different")]:
        n=sum(r["gold"]==gold for r in rows)
        rates.append(counts[gold,label]/n if n else None)
    enough=all(len({r["group"] for r in rows if r["gold"]==g})>=100 for g in ("equivalent","meaning changed"))
    protected=[r for r in rows if r["protected"] and r["gold"]=="meaning changed"]
    gate=bool(enough and protected and min(rates)>=.95 and all(r["label"]!="same" for r in protected))
    return dict(n=len(rows),confusion={str(k):v for k,v in counts.items()},gate=gate,
                balanced=sum(rates)/2 if None not in rates else None,
                abstained=sum(r["label"]=="unresolved" for r in rows))
