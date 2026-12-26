"""Controlled display histories. Ground truth and scenario never enter the policy."""
from e4_jobs import check, image, evidence, ideal, oracle

YES=(170,340)
NO=(190,180)
# first and second display, prior decision, latent latest display, change flag, common source
SCENES={
    "clean":(YES,YES,"true",YES,False,False),
    "fault":((151,310),YES,"true",YES,False,False),
    "uncertain":((100,250),(100,251),"unknown",(100,251),False,False),
    "conflict":(YES,NO,"false",NO,False,False),
    "change":(NO,YES,"false",YES,True,False),
    "duplicate":((151,310),(151,310),"true",(151,310),False,True),
}
POLICIES=["single","always","confidence","consistency","budget"]


def again(policy,answer,confidence,prior,changed,duplicate,price,budget):
    weak=confidence<80 or answer=="unknown"
    mismatch=prior!=answer or changed
    return {"single":False,"always":True,"confidence":weak,
            "consistency":mismatch,
            "budget":not duplicate and price<=budget and (weak or mismatch)}[policy]


def combine(first,second,changed,duplicate):
    if duplicate:
        return first
    if changed or first=="unknown":
        return second
    return first if first==second else "unknown"


def replay(jobs,policy,price):
    results={}
    for name,(one,two,prior,latent,changed,duplicate) in SCENES.items():
        def observe(pair,i):
            r=evidence(jobs.engine,image(*pair,i),[0,0,800,400])
            return r,check(r,jobs.rpc("fresh",r))
        r,first=observe(one,0)
        confidence=min(t["confidence"] for t in r["tokens"])
        more=again(policy,first,confidence,prior,changed,duplicate,price,15_000_000)
        ids=[r["expected"]["id"]]
        answer=first
        if more:
            s,second=observe(two,int(not duplicate))
            ids.append(s["expected"]["id"])
            if duplicate!=(ids[0]==ids[1]):
                raise ValueError("source mismatch")
            answer=combine(first,second,changed,duplicate)
        target=oracle(ideal(r,*latent),"joint")["answer"]
        results[name]=dict(first=first,confidence=confidence,answer=answer,
                           target=target,sources=ids,correct=answer==target and answer!="unknown")
    return results
