"""Generated M4 readings. Decisions never see latent displays."""
import random
from time import perf_counter_ns as clock

from e4_jobs import evidence, frame, np, panel, digest, oracle
from e4_looks import combine
from sources import cv

POLICIES=["single","always","confidence","consistency","redundancy","priced"]


def scene(g,i,seed=85100):
    rng=random.Random(seed+100*g+i)
    def pair(high):
        a=rng.randint(70,210)
        return a,rng.randint(max(255,a+105),370) if high else rng.randint(110,245)
    truth=bool(rng.getrandbits(1))
    target=pair(truth)
    kind=rng.choices(["stable","change","conflict","duplicate","false_display","repeat_fault"],
                     [11,3,2,4,4,2])[0]
    a=pair(not truth) if kind in ("change","false_display","repeat_fault") else target
    b=pair(not truth) if kind=="conflict" else target
    prior=truth if rng.random()<.8 else not truth
    return dict(one=a,two=b,truth=str(truth).lower(),prior=str(prior).lower(),
                kind=kind,style=g%8,shift=rng.randrange(-35,36),seed=seed+100*g+i,
                cap=rng.choice([.5,1.5,2.]),changed=kind=="change",
                duplicate=kind in ("duplicate","repeat_fault"))


def read_display(j,s,second):
    if s["duplicate"]:
        second=False
    a,b=s["two" if second else "one"]
    style=0 if second else s["style"]
    variant={1:"duplex",2:"blur",3:"occlusion"}.get(style,"base")
    pic=panel(a/10,b/10,variant)
    if style==4:
        pic=cv.convertScaleAbs(pic,alpha=.36,beta=80)
    if style==5:
        pic=cv.warpPerspective(pic,np.array([[1.,.04,0],[0,1,0],[.00009,0,1]]),
                               (800,400),borderValue=(255,255,255))
    if style==6:
        pic=cv.warpAffine(pic,np.float32([[1,0,s["shift"]],[0,1,7]]),(800,400),
                          borderValue=(255,255,255))
    if style==7:
        noise=np.random.default_rng(s["seed"]).normal(0,32,pic.shape[:2])
        pic=np.clip(pic+noise[:,:,None],0,255).astype("uint8")
    rgb=np.full((400,840,3),255,np.uint8)
    rgb[:,:800]=pic
    seq=s["seed"]*2+int(second)
    item=frame(rgb,"a2",seq,seq*100000000,"fixture.ns")
    item.meta["id"]=f"a2/1/{seq}/"+digest(rgb.tobytes())[:32]
    r=evidence(j.engine,item,[0,0,800,400])
    result=j.rpc("fresh",r)
    answer="unknown"
    if "Ok" in result:
        if result["Ok"]!=oracle(r,"joint"):
            raise ValueError("A2 evidence discrepancy")
        answer=result["Ok"]["answer"]
    elif "Err" not in result:
        raise ValueError("invalid receipt")
    return answer,min(t["confidence"] for t in r["tokens"]),item.meta["id"]


def decide(policy,answer,confidence,prior,changed,duplicate,price,cap):
    weak=confidence<80 or answer=="unknown"
    surprise=changed or prior!=answer
    eligible=(weak or surprise) and not duplicate
    return dict(single=False,always=True,confidence=weak,consistency=surprise,
                redundancy=eligible,priced=eligible and price<=cap)[policy]


def play(row,policy,price,live=None):
    s=row["s"]
    a,c,_=read_display(live,s,False) if live else row["first"]
    take=decide(policy,a,c,s["prior"],s["changed"],s["duplicate"],price,s["cap"]*price)
    if take:
        b,_,_=read_display(live,s,True) if live else row["second"]
        a=combine(a,b,s["changed"],s["duplicate"])
    return a,take


def collect_scene(j,s):
    start=clock()
    first=read_display(j,s,False)
    mid=clock()
    second=first if s["duplicate"] else read_display(j,s,True)
    end=clock()
    if (first[2]==second[2])!=s["duplicate"]:
        raise ValueError("correlation")
    return dict(s=s,first=first,second=second,cost=[mid-start,mid-start if s["duplicate"] else end-mid])
