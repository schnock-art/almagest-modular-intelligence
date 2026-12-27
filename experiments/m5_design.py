"""Frozen generators. Only the evaluator sees unchosen service costs."""
import random
from statistics import median
from time import perf_counter_ns as clock

POLICIES = "never lru threshold history adaptive fifo lfu frequency random expiry cost density copy".split()
REGIMES = "stable silent gradual cycle shock revision demand temporary".split()
REFRESH = "never indefinite periodic context evidence explore".split()


def jobs(seed, kind):
    rng = random.Random(seed)
    versions = [0]*64
    rows = []
    length = dict(stable=96, mixed=1200, drift=300, cheap=1200)[kind]
    for t in range(length):
        if kind == "stable":
            key = rng.randrange(3)
        elif kind == "cheap" or (kind == "mixed" and rng.random() < .94):
            key = rng.randrange(16, 64)
        elif kind == "mixed":
            key = rng.randrange(3)
        else:
            # Return to the original neighbourhood in the fourth quarter.
            base = [0, 4, 8, 0][t//75]
            key = base + rng.randrange(4) if rng.random() < .82 else rng.randrange(16)
            if rng.random() < .08:
                versions[key] += 1
        n = 1 if key >= 16 else [24, 40, 56, 16][(key+seed)%4]
        rows.append([key, versions[key], n, rng.randrange(10000)])
    return rows


def request(seed, kind, policy, small=False, trace=False, loops=1):
    return dict(seed=seed, jobs=jobs(seed, kind), policy=policy, cap=3 if small else 6,
                bytes=32768 if small else 65536, loops=loops, trace=trace)


def stream(bank, seed, regime):
    rng = random.Random(seed)
    # R1 calibration and service blocks remain distinct.
    calibration, service = [[median(v) for v in b] for b in bank["blocks"]]
    change = rng.randrange(10, 17)
    seq = []
    for t in range(40):
        late = t >= change
        factor = dict(stable=2, silent=.25 if late else 2,
                      gradual=max(.2, 2-t*.065), cycle=.3 if t%14>=7 else 2,
                      shock=2 if late else .3, revision=.3 if late else 2,
                      demand=.55, temporary=.25 if change<=t<change+5 else 2)[regime]
        demand = (1 if not late else 20) if regime=="demand" else rng.choice([3,6,12])
        rev = int(regime=="revision" and late)
        noise = rng.uniform(.96, 1.04)
        def adjust(pair):
            return [round(pair[0]*noise), round(pair[1]*noise*factor)]
        seq.append(dict(demand=demand, rev=rev, setup=int(2*calibration[0]),
                        trial=adjust(calibration), service=adjust(service)))
    return seq


def replay(seq, policy):
    last = None
    rows = []
    for t, x in enumerate(seq):
        start = clock()
        demand, revision, setup = x["demand"], x["rev"], x["setup"]
        expired = last is None or last[0]!=revision
        age = t-last[1] if last else 0
        probe = policy!="never" and (expired or
            (policy=="periodic" and age>=8) or
            (policy=="context" and age>=4 and demand*age>=72) or
            (policy=="explore" and age>=12) or
            (policy=="evidence" and last is not None and abs(last[4]-last[3])>last[3]*.25))
        if probe:
            a,b = x["trial"]
            last = [revision,t,a,b,b]
        use = last is not None and demand*(last[2]-last[3])>setup
        overhead = clock()-start
        # Reveal selected service only after selection. No unchosen feedback.
        if use:
            last[4] = x["service"][1]
        rows.append([probe,use,overhead])
    return rows


def bill(seq, rows):
    totals = dict(service=0,trials=0,overhead=0,oracle=0,missed=0,probes=0)
    for x,(probe,use,cost) in zip(seq,rows,strict=True):
        a,b = x["service"]
        options = [x["demand"]*a,x["demand"]*b+x["setup"]]
        totals["service"] += options[use]
        totals["trials"] += (sum(x["trial"])+x["setup"])*probe
        totals["overhead"] += cost
        totals["oracle"] += min(options)
        totals["missed"] += options[use]-min(options)
        totals["probes"] += probe
    totals["total"] = sum(totals[k] for k in ("service","trials","overhead"))
    return totals
