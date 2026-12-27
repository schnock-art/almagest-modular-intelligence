"""Exploratory tests of reuse and confidence after primary evaluation."""
from statistics import median,mean
import random
import sys
from time import perf_counter_ns as clock
from a41_review import load
from a41_core import investigate,bit
from a41_extra import numerical
from m314_store import BASE,exclusive,atomic,encode


def run(path):
    blocks,(table,_),prices,_,_=load(path)
    costs=[]
    estimates=[]
    solved=0
    twins=0
    for b in blocks:
        for a in b["active"]:
            r=a["paths"]["counter"]
            estimates.append((1/len(r["start"]),int(r["start"][0]==a["target"])))
        # On the supplied domain both strict order and a rule changing beyond 10 agree.
        twins+=b["absence"]["inside"]["keep"]==b["absence"]["unseen"]["keep"]
        x=b["service"]
        target=x["target"]
        goal=x["goal"]
        amounts=[prices[str(n)] for n in x["sizes"]]
        initial=x["regimes"]["full"]["voi"]["trace"]["initial"]
        def read(i):
            return bit(table[target],numerical(i,x["sizes"][i]))
        rng=random.Random(b["seed"]+2100+37)
        if rng.randrange(len(table))!=target:
            raise ValueError("scope")
        order=rng.sample(range(13),13)
        if order[2]!=goal or order[:2]!=[i for i,_ in initial] or [rng.choice([4,4,72]) for _ in order]!=x["sizes"]:
            raise ValueError("replay mismatch")
        times={k:[] for k in ("direct","memo","voi","goal")}
        for _ in range(5):
            for k in rng.sample(list(times),len(times)):
                start=clock()
                if k=="direct":
                    answers=[read(goal) for _ in range(8)]
                elif k=="memo":
                    answers=[read(goal)]*8
                else:
                    state=investigate(table,initial,order,"voi" if k=="voi" else "counter",
                                      read,amounts,limit=6,goal=goal,value=amounts[goal]*8)
                    outcomes={bit(table[j],goal) for j in state["ids"]}
                    answers=[outcomes.pop() if len(outcomes)==1 else read(goal)]*8
                times[k].append(clock()-start)
                if answers!=[bit(table[target],goal)]*8:
                    raise ValueError("outcome")
                solved+=len(answers)
        costs.append({k:median(v) for k,v in times.items()})
    result=dict(means_ns={k:mean(row[k] for row in costs) for k in costs[0]},solved=solved,twins=twins,
                uniform_prior_mean=mean(x for x,y in estimates),actual_first=mean(y for x,y in estimates),
                brier=mean((x-y)**2 for x,y in estimates))
    atomic(path/"sensitivity.json",encode(result))
    print(result)


if __name__=="__main__":
    with exclusive(BASE/"benchmark.lock"):
        run(BASE/"a41"/str(int(sys.argv[1])))
