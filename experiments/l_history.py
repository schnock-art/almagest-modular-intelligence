"""Read-only E4.2 diagnosis. No training or evaluation import."""
from collections import Counter
import json
from e42_review import rows
from e42 import STUDY
from e42_bridge import score
from a3_external import ALIAS


def diagnose():
    cases,_,arms,_=rows(STUDY/"2")
    for model in "qgs":
        for arm in ["typed","program"]:
            counts=Counter()
            for r in arms[f"scene.gpu-{model}.{arm}"]:
                c=cases[r["case"]]
                ops=[o for o,_,_ in c["ref"]]
                if arm=="typed" and ("union" in ops or "intersect" in ops or any(o.startswith("equal_") and o!="equal_integer" for o in ops)):
                    counts["outside_template"]+=1
                if r["ok"]:
                    counts["fragile" if False in r.get("counter",[]) else "correct"]+=1
                    continue
                if not r["response"] or r["state"]=="failed":
                    counts["missing_or_limit"]+=1
                    continue
                obj=json.loads(r["response"])
                if r["state"]=="executed":
                    got=r["steps"][0]
                    def operands(seq,op):
                        return [p for o,_,p in seq if o.startswith(op)]
                    issue="relation" if operands(got,"relate")!=operands(c["ref"],"relate") else "binding" if operands(got,"filter")!=operands(c["ref"],"filter") else "scope_or_goal"
                    counts["wrong_"+issue]+=1
                else:
                    counts[r["state"]]+=1
                    fixed={k:" ".join(ALIAS.get(t,t) for t in v.split() if t not in ("thing","object","things","objects")) for k,v in obj.items()}
                    if score(json.dumps(fixed),arm,c["scene"])[0]==c["gold"]:
                        counts["lexical_hit"]+=1
            print(model,arm,dict(counts))


if __name__=="__main__":
    diagnose()
