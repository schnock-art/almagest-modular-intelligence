# SPDX-License-Identifier: MPL-2.0
from io import BytesIO
from time import perf_counter_ns as now
from zlib import crc32
import numpy as np
import l5_data as old
from l5_model import encode, fit, infer
from rose_history import check
from rose_panel import OMIT, augment


def sparse(q, doc):
    return encode(q, doc, 4096)[:2]


def bilinear(q, doc, variant):
    # All possible relational counts. No predicted or reference goal selects one.
    colors = [o["color"] for o in sorted(doc["objects"], key=lambda x: x["x"])]
    features = [1.0]
    for a in ("green", "yellow"):
        j = colors.index(a)
        for side in (colors[:j], colors[j + 1 :]):
            for t in ("red", "blue"):
                n = side.count(t)
                features.extend([n / 4, float(n == 0)])
                if variant == "bins":
                    features.extend(float(n == k) for k in range(1, 9))
    ids, c, _ = encode(q, {"objects": []}, 256)
    v = np.asarray(features, "f")
    use = np.flatnonzero(v)
    return (ids[:, None] * len(v) + use).ravel(), (
        c[:, None] * v[use] / np.linalg.norm(v)
    ).ravel()


def split(i):
    return [i // 8, i // 4 % 2, i // 2 % 2, i % 2]


def train(rows, arm, s, epochs):
    if arm in ("flat", "slots"):
        rows = [r for r in rows if r["i"] not in OMIT]
    if arm == "repeat":
        rows = [dict(r, q=old.render(r["i"], old.TRAIN[0])) for r in rows]
    if arm == "aug":
        order = np.random.default_rng(200 + s).permutation(len(rows))
        changed = set(order[: len(rows) // 2])
        rows = [
            dict(r, q=augment(r["q"], j // 3)) if j in changed else r
            for j, r in enumerate(rows)
        ]
    if arm not in ("slots", "bins", "cross"):
        return fit(rows, rows[:24], 4096, s, epochs, "typed")[0]
    slots = arm == "slots"
    w = np.zeros((4096, 9) if slots else (256 * (81 if arm == "bins" else 17), 24), "f")
    data = []
    for r in rows:
        args = r["q"], r["doc"]
        u, c = sparse(*args) if slots else bilinear(*args, arm)
        labels = split(r["i"]) if slots else [old.ANS.index(r["y"])]
        data.append((u, c, labels))
    rng = np.random.default_rng(s)
    for _ in range(epochs):
        for j in rng.permutation(len(data)):
            u, c, labels = data[j]
            z = c @ w[u]
            for part, y in zip(np.split(z, [3, 5, 7]) if slots else [z], labels):
                part[:] = np.exp(part - part.max())
                part /= part.sum()
                part[y] -= 1
            w[u] -= 0.8 * c[:, None] * z
    return w


def predict(w, q, doc, arm):
    if arm in ("bins", "cross"):
        u, c = bilinear(q, doc, arm)
        return old.ANS[int((c @ w[u]).argmax())]
    if arm == "slots":
        u, c = sparse(q, doc)
        return sum(
            int(part.argmax()) * scale
            for part, scale in zip(np.split(c @ w[u], [3, 5, 7]), (8, 4, 2, 1))
        )
    return infer(w, q, doc)[0]


def compact(w):
    buf = BytesIO()
    np.save(buf, w, allow_pickle=False)
    dense = buf.getvalue()
    buf = BytesIO()
    ids = np.flatnonzero(w.any(axis=1))
    np.savez_compressed(buf, index=ids, values=w[ids], shape=w.shape)
    candidate = buf.getvalue()
    with np.load(BytesIO(candidate), allow_pickle=False) as z:
        reconstructed = np.zeros(tuple(z["shape"]), "f")
        reconstructed[z["index"]] = z["values"]
    check(reconstructed.tobytes() == w.tobytes(), "compact drift")
    return dense, min((dense, candidate), key=len)


def occupancy(rows):
    hits = np.zeros(4096, int)
    unique = set()
    active = []
    for r in rows:
        q = " " + r["q"].lower() + " "
        unique.update(q[j : j + n] for n in (2, 3, 4) for j in range(len(q) - n + 1))
        for j, o in enumerate(sorted(r["doc"]["objects"], key=lambda x: x["x"])):
            unique.update([f"pos{j}:{o['color']}", "bag:" + o["color"]])
        ids, _ = sparse(r["q"], r["doc"])
        hits[ids] += 1
        active.append(len(ids))
    occupied = len({crc32(t.encode()) % 4096 for t in unique})
    check(occupied == np.count_nonzero(hits), "occupancy")
    return dict(
        unique=len(unique),
        occupied=occupied,
        collision=1 - occupied / len(unique),
        active_mean=float(np.mean(active)),
        per_epoch=hits.tolist(),
    )


def develop(rows, dev, seed, epochs, short, arms):
    out = {}
    metrics = {}
    for arm in arms:
        t = now()
        w = train(rows[:short] if arm == "short" else rows, arm, seed, epochs)
        elapsed = now() - t
        out[arm] = w
        hits = 0
        for r in dev:
            pair = [r["doc"], old.reflect(r["doc"])]
            hits += all(
                predict(w, r["q"], d, arm)
                == (old.oracle(r["i"], d)[1] if arm in ("cross", "bins") else r["i"])
                for d in pair
            )
        metrics[arm] = dict(
            dev=hits / len(dev),
            ns=elapsed,
            allocated=w.size,
            nonzero=int(np.count_nonzero(w)),
            bytes=w.nbytes,
        )
        if arm == "full":
            # Diagnostic only. Preserve every fitted coefficient for confirmation.
            active = np.flatnonzero(w)
            ordered = active[np.argsort(abs(w.ravel()[active]))]
            rng = np.random.default_rng(seed)
            shuffled = rng.permutation(active)
            tests = {}
            for name, idx in [
                ("low", ordered),
                ("high", ordered[::-1]),
                ("random", shuffled),
            ]:
                probe = w.copy()
                probe.ravel()[idx[: len(idx) // 2]] = 0
                tests[name] = sum(
                    predict(probe, r["q"], r["doc"], arm) == r["i"] for r in dev
                )
            tests["original"] = sum(
                predict(w, r["q"], r["doc"], arm) == r["i"] for r in dev
            )
            tests["n"] = len(dev)
            metrics[arm]["half_pruning"] = tests
            scales = []
            for length in [1, 2, 4, 8]:
                samples = []
                for r in dev:
                    # Same grammar, redundant whitespace only, no extra instruction.
                    text = r["q"].replace(" ", " " * length)
                    idx, _, stages = infer(w, text, r["doc"])
                    samples.append(
                        [
                            len(text),
                            len(sparse(text, r["doc"])[0]),
                            sum(stages),
                            idx == r["i"],
                        ]
                    )
                scales.append(
                    dict(
                        spaces=length,
                        mean=np.mean(samples, axis=0).tolist(),
                        median_ns=float(np.median(np.array(samples)[:, 2])),
                    )
                )
            metrics[arm]["scales"] = scales
    return out, metrics
