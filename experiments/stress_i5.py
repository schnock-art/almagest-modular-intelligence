"""Deterministic stress grid registered separately in docs/i5-stress.md."""
from collections import Counter
from itertools import product
from i5_plan import choices, decide
from i5_tasks import verify


def trial(jobs, policy, flip):
    slot = spent = 0
    trace = []
    stats = Counter()
    for i,job in enumerate(jobs):
        # Environment publishes a forecast. The decision sees no actual future.
        cue = [(float((next_job==1) ^ (flip and h>3)),0)
               for h,next_job in enumerate(jobs[i+1:],1)]
        action = decide(policy,slot,job,cue,jobs[:i],stats)
        stats["dispatch"] += 1
        options = {a:(c,s) for a,c,s in choices(slot,job)}
        if spent+options[action][0]>28:
            action = min(options,key=lambda a:options[a][0])
        fee,slot = options[action]
        if spent+fee>28:
            break
        spent += fee
        trace.append([action,spent,slot])
    complete = verify(trace,jobs,[False]*8)
    work = stats["dispatch"]+stats["states"]
    return complete,spent,work


def main():
    for flip in (False,True):
        counts = Counter()
        first = None
        for jobs in product((1,2),repeat=8):
            outcomes = {}
            for p in ("four","eight","net","adaptive"):
                done,spent,work = trial(jobs,p,flip)
                outcomes[p] = done
                counts[p] += done
                for rate in (16,64):
                    counts[p+str(rate)] += done and spent*rate+work<=28*rate
            if outcomes["four"] and not outcomes["eight"]:
                first = first or jobs
                counts["four_only"] += 1
            counts["eight_only"] += outcomes["eight"] and not outcomes["four"]
        print("flip",flip,dict(counts),"first reversal",first)


if __name__=="__main__":
    main()
