"""Serialized operational memory and finite relational investigation."""
import random
import struct
from itertools import permutations
from collections import Counter
from a45_probes import bridges, infer, reachable

BANKS = [list(range(32*i,32*i+32)) for i in range(5)]
ARMS = "random recent frequency present fixed expected anticipate diverse".split()


def retain(raw, arm, forecast, history, seed):
    rng = random.Random(seed)
    if arm == "random":
        ids = rng.sample(range(1000),32)
    elif arm == "recent":
        ids = range(968,1000)
    elif arm == "diverse":
        ids = [BANKS[i%4][i//4] for i in range(32)]
    elif arm in ("frequency","present","fixed","expected"):
        bank = {"frequency":Counter(history).most_common(1)[0][0],"present":0,
                "fixed":1,"expected":max(range(4),key=forecast.__getitem__)}[arm]
        ids = BANKS[bank]
    else:
        # Eight successive four-field purchases. Diminishing value for repeat coverage.
        ids = []
        counts = [0]*4
        for _ in range(8):
            b = max(range(4),key=lambda i:forecast[i]/(1+counts[i]/4))
            k = counts[b]*4
            ids.extend(BANKS[b][k:k+4])
            counts[b] += 1
    return b"I5v1"+b"".join(struct.pack(">HB",i,raw[i]) for i in ids)


def unpack(blob):
    if len(blob)!=100 or blob[:4]!=b"I5v1":
        raise ValueError("format")
    fields = dict(struct.iter_unpack(">HB",blob[4:]))
    if len(fields)!=32 or max(fields)>=1000:
        raise ValueError("index")
    return fields


def recover(fields, questions):
    return [None if i not in fields or j not in fields else
            (fields[i]+fields[j] if op=="sum" else fields[i]^fields[j] if op=="xor"
             else fields[i]*fields[j]) for i,j,op in questions]


def memory(seed):
    rng = random.Random(seed)
    raw = rng.randbytes(1000)
    history = rng.choices(range(4),[6,2,1,1],k=64)
    prediction = rng.randrange(1,4)
    b = rng.choices(range(4),[7 if j==prediction else 1 for j in range(4)])[0]
    forecasts = {"good":[1+6*int(i==prediction) for i in range(4)],"partial":[1+2*(i==prediction) for i in range(4)],
                 "bad":[1+6*int(i==prediction%3+1) for i in range(4)],"absent":[1]*4}
    streams = {}
    for bank in range(5):
        order = rng.sample(BANKS[bank],32)
        for op in ("sum","xor","product"):
            streams[bank,op] = [(i,j,op) for i,j in zip(order,order[1:]+order[:1])]
    def rate(fields, bank, op="sum"):
        questions = streams[bank,op]
        answers = recover(fields,questions)
        for (i,j,_),a in zip(questions,answers):
            x,y = raw[i],raw[j]
            truth = {"sum":x+y,"xor":(x|y)-(x&y),"product":x*y}[op]
            if (a is None)!=(i not in fields or j not in fields) or a is not None and a!=truth:
                raise ValueError("wrong memory decision")
        return sum(a is not None for a in answers)/32
    rows = {}
    for label,f in forecasts.items():
        for arm in ARMS:
            fields = unpack(retain(raw,arm,f,history,seed))
            rows[label+"/"+arm] = [rate(fields,i,o) for i,o in
                [(0,"sum"),(0,"xor"),(b,"sum"),(b,"xor"),(4,"product"),(prediction,"sum"),(prediction,"xor")]]
    # A 100-byte sum-only representation loses operand distinctions.
    sums = b"I5s1"+b"".join(struct.pack(">BH",i,raw[i]+raw[(i+1)%32]) for i in BANKS[0])
    lookup = dict(struct.iter_unpack(">BH",sums[4:]))
    if len(sums)!=100 or any(lookup[i]!=raw[i]+raw[(i+1)%32] for i in BANKS[0]):
        raise ValueError("sum index")
    rows["sum_only"] = [sum(j==(i+1)%32 or i==(j+1)%32 for i,j,_ in streams[0,"sum"])/32,
                        0,sum(j==(i+1)%32 or i==(j+1)%32 for i,j,_ in streams[b,"sum"])/32,0,0,0,0]
    rows["full"] = [rate(dict(enumerate(raw)),i,o) for i,o in
                    [(0,"sum"),(0,"xor"),(b,"sum"),(b,"xor"),(4,"product"),(prediction,"sum"),(prediction,"xor")]]
    rows["oracle"] = [rate({j:raw[j] for j in BANKS[i]},i,o) for i,o in
                      [(0,"sum"),(0,"xor"),(b,"sum"),(b,"xor"),(4,"product"),(prediction,"sum"),(prediction,"xor")]]
    # Twin worlds agree on the retained representation and disagree on the omitted byte.
    saved = unpack(retain(raw,"anticipate",forecasts["good"],history,seed))
    missing = next(i for i in range(1000) if i not in saved)
    twin = bytearray(raw)
    twin[missing] ^= 1
    if unpack(retain(twin,"anticipate",forecasts["good"],history,seed))!=saved:
        raise ValueError("unstable twin")
    if recover(saved,[(missing,missing,"sum")])!=[None]:
        raise ValueError("unsupported commitment")
    # Paired educational intervention with exactly 64 previous questions per pupil.
    schools = [rng.choices(range(4),[8 if j==i else 1 for j in range(4)],k=64) for i in range(4)]
    def pupil(h):
        return unpack(retain(raw,"anticipate",[h.count(i) for i in range(4)],h,seed))
    pupils = list(map(pupil,schools))
    uniform = pupil(list(range(4))*16)
    random_pupil = pupil(rng.choices(range(4),k=64))
    development = []
    # Rebuild each pupil independently after overwriting both the history and stored fields.
    reset = []
    for h,fields in zip(schools,pupils):
        h0, fields0 = h.copy(), fields.copy()
        h0[:] = list(range(4))*16
        fields0.clear()
        fields0.update(pupil(h0))
        reset.append(fields0)
    for i,a in enumerate(pupils):
        j = (i+1)%4
        other = pupils[j]
        transplanted = pupil(schools[j])
        development.append(dict(matched=rate(a,i),exchanged=rate(a,j),unknown=rate(a,4,"product"),
            overlap=len(a.keys() & other.keys())/32,forecast_swap=rate(transplanted,i),
            evidence_swap=rate(other,i),removed_after=rate(a,i),removed_before=rate(uniform,i),
            random=rate(random_pupil,i),identical=rate(pupil(schools[i]),i),
            equal_gap=abs(rate(reset[i],i)-rate(reset[j],i))))
    return dict(rows=rows,development=development)


def consequence(source, edges, root, goal, spread):
    # Infer an embedding. Additional arcs need not belong to the source.
    if not reachable(edges,root,goal):
        return False
    if spread and sum(reachable(edges,root,i) for i in range(6))!=5:
        return False
    for middle in permutations(set(range(6))-{root,goal},3):
        m = (root,*middle,goal)
        if all((m[u],m[v]) in edges for u,v in source.edges(2)):
            if not reachable(edges-{(m[3],goal)},root,goal):
                return True
    return False


def truth_for(edges,root,goal,spread):
    # Independent path enumeration: two distinct diamond arms and a shared final edge.
    paths = []
    def visit(path):
        if path[-1]==goal:
            paths.append(path)
        for u,v in edges:
            if path[-1]==u and v not in path:
                visit(path+[v])
    visit([root])
    nodes = {root}
    for _ in range(6):
        nodes |= {v for u,v in edges if u in nodes}
    return (not spread or len(nodes)==5) and len({tuple(p[-2:]) for p in paths})==1 and len(
        {p[1] for p in paths if len(p)==4})>=2


def relations(seed):
    rows = []
    for domain,fault,src,t,g,guards,_ in bridges(seed):
        edges = t.edges(2)
        for spread in (False,True):
            valid = all(guards) and truth_for(edges,t.root,g,spread)
            # Mask one observed or absent relation. Both worlds are available, ordering is fixed.
            edge = (t.root,g) if seed%2 else (g,t.root)
            worlds = [edges-{edge},edges|{edge}]
            votes = [all(guards) and consequence(src,e,t.root,g,spread) for e in worlds]
            query = votes[0]!=votes[1]
            answer = votes[int(edge in edges)] if query else votes[0]
            results = dict(purpose=answer,unobserved=None if query else answer,
                exhaustive=all(guards) and consequence(src,edges,t.root,g,spread))
            for arm in ("analog","inferred","direct","degree"):
                results[arm] = infer(src,t,g,guards,arm)
            needed = all(guards) and truth_for(worlds[0],t.root,g,spread)!=truth_for(worlds[1],t.root,g,spread)
            results["guard"] = all(guards) and len(edges)==5 and (t.root,g) not in edges
            rows.append([domain,fault,spread,valid,query,needed,results])
    return rows


def options(seed):
    """Two-stage evidence choice. Only investigation reveals the later request early."""
    rng = random.Random(seed)
    rows = []
    for p,fee in [(0.,3),(.5,1),(.5,4),(.95,2)]:
        # One original or one procedure fits locally. Archive restoration costs two.
        expected = {"retain":10*p,"compile":10*(1-p),"archive":10-2-2*p,
                    "investigate":10-fee}
        pick = max(expected,key=expected.get)
        original = rng.random()<p
        for arm in [*expected,"selected"]:
            a = pick if arm=="selected" else arm
            keep = original if a=="investigate" else a=="retain"
            price = fee if a=="investigate" else 2+2*original if a=="archive" else 0
            delivered = a=="archive" or keep==original
            rows.append([arm,price,10*int(delivered)])
    return rows
