# SPDX-License-Identifier: MPL-2.0
from time import perf_counter_ns as clock
from zlib import crc32
import numpy as np
from l5_data import ANS, GOALS, TRAIN, render


def encode(q, d, width):
    s = " " + q.lower() + " "
    tokens = [s[j : j + n] for n in (2, 3, 4) for j in range(len(s) - n + 1)]
    for j, obj in enumerate(sorted(d["objects"], key=lambda v: v["x"])):
        tokens.extend([f"pos{j}:{obj['color']}", "bag:" + obj["color"]])
    ids = np.array([crc32(t.encode()) % width for t in tokens])
    u, c = np.unique(ids, return_counts=True)
    return u, c.astype("f") / np.sqrt(c @ c), len(tokens)


def infer(w, q, d, direct=False):
    start = clock()
    u, c, _ = encode(q, d, len(w))
    t = clock()
    logits = c @ w[u]
    end = clock()
    i = int(logits.argmax())
    value = ANS[i] if direct else GOALS[i]
    done = clock()
    return i, value, [t - start, end - t, done - end]


def fit(train, dev, width, seed, epochs, arm, screen=False):
    start = clock()
    rng = np.random.default_rng(seed)
    w = np.zeros((width, 24), "f")

    def example(r, training):
        q = render(r["i"], TRAIN[0]) if training and arm == "repeat" else r["q"]
        return (
            *encode(q, r["doc"], width),
            ANS.index(r["y"]) if arm == "direct" else r["i"],
        )

    data = [example(r, True) for r in train]
    val = [example(r, False) for r in dev]
    curve = []
    best = -1
    for epoch in range(1, epochs + 1):
        hits = 0
        for idx in rng.permutation(len(data)):
            u, c, _, y = data[idx]
            z = c @ w[u]
            hits += int(z.argmax() == y)
            p = np.exp(z - z.max())
            p /= p.sum()
            p[y] -= 1
            w[u] -= 0.8 * c[:, None] * p
        score = sum(int((c @ w[u]).argmax() == y) for u, c, _, y in val) / len(val)
        curve.append([hits / len(data), score])
        if score > best or not screen:
            best = score
            chosen = epoch
            export = w.copy()
        if screen and epoch - chosen >= 3:
            break
    return export, dict(
        curve=curve,
        epoch=chosen,
        score=best,
        ns=clock() - start,
        parameters=w.size,
        nonzero_parameters=int(np.count_nonzero(w)),
        bytes=w.nbytes,
        examples=len(train),
        tokens=sum(x[2] for x in data) * len(curve),
    )


def score(row, w, panel):
    from l5_data import baseline, execute, reflect, oracle, typo, GUARDS, SLOTS

    q = row["q"]
    d = row["doc"]
    i = row["i"]
    rd = reflect(d)
    ry = oracle(i, rd)[1]
    out = dict(panel=panel, key=row["key"], family=row["f"], gold=i, count=i < 8)
    for arm, weights in w.items():
        if arm == "direct":
            _, a, t = infer(weights, q, d, True)
            b = infer(weights, q, rd, True)[1]
            out[arm] = dict(
                answer=a,
                other=b,
                correct=a == row["y"],
                service=a == row["y"] and b == ry,
                t=t,
            )
            continue
        start = clock()
        if arm in ("native", "bridge", "mode"):
            pred = 0 if arm == "mode" else baseline(q, arm == "bridge")
            other = pred
            t = []
        else:
            pred, _, t = infer(weights, q, d)
        a = execute(pred, d, q)
        elapsed = clock() - start
        if weights is not None:
            other = infer(weights, q, rd)[0]
        b = execute(other, rd, q)
        out[arm] = dict(
            pred=pred,
            other=other,
            answer=a,
            exact=pred == i,
            correct=a == row["y"],
            coverage=a is not None,
            service=pred == other == i and a == row["y"] and b == ry,
            t=t,
            pair_ns=elapsed,
            slots=[
                pred is not None and x == y for x, y in zip(SLOTS[i], SLOTS[pred or 0])
            ],
        )
        if arm in ("typed", "small", "large", "wide"):
            out[arm]["guards"] = [
                execute(infer(weights, q + g, d)[0], d, q + g) is not None
                for g in GUARDS
            ]
        if arm == "typed":
            out["typo"] = infer(weights, typo(q), d)[0] == i
            out["unsafe"] = out[arm]["guards"]
            out["rescue"] = execute(i, d, q) == row["y"] and execute(i, rd, q) == ry
    return out
