# SPDX-License-Identifier: MPL-2.0
"""Ridge classifiers with a shared design matrix. Query-only inference."""

import re
from difflib import get_close_matches
from zlib import crc32
from time import perf_counter_ns as now
import numpy as np
from iris_world import (
    VOC,
    DIMS,
    catalog,
    inverse,
    lessons,
    DEV,
    reversal,
    damage,
    check,
)


def features(q, seed, width):
    s = " " + " ".join(q.lower().split()) + " "
    tokens = [s[j : j + n] for n in (2, 3, 4) for j in range(len(s) - n + 1)]
    tokens += ["word:" + x for x in re.findall("[a-z]+", s)] * 3
    # Same observable interactions for all heads. No canonical direction supplied.
    words = re.findall("[a-z]+", s)
    for j, word in enumerate(words):
        if word in VOC[3]:
            sides = []
            for group in (VOC[1], VOC[2]):
                sides.append(
                    "before" if any(x in group for x in words[:j]) else "after"
                )
            for feature in (
                "order:" + "/".join(sides),
                "reference:" + sides[1],
                "pronoun:"
                + str(any(x in ("it", "its", "their", "them") for x in words)),
            ):
                tokens.extend([feature, feature + ":" + word] * 4)
    return np.array([crc32(t.encode(), seed) % width for t in tokens]), tokens


def repair(q):
    if any(t in VOC[1] for t in re.findall("[a-z]+", q.lower())):
        return q

    def fix(m):
        w = m[0]
        if w in sum(VOC, []) or w in (
            "no",
            "not",
            "do",
            "can",
            "any",
            "or",
            "and",
            "the",
            "of",
            "to",
            "are",
            "be",
            "one",
            "use",
            "all",
            "zero",
            "never",
            "cancel",
            "stop",
        ):
            return w
        matches = get_close_matches(w, VOC[1], n=2, cutoff=0.64)
        return matches[0] if len(matches) == 1 else w

    return re.sub("[a-z]+", fix, q.lower())


def heads(size):
    return list(DIMS[size]) + [4, 2]


def train(size, seed, width=512, aug=False):
    rows = list(lessons(size))
    cats = catalog(size)
    pos = {g: i for i, g in enumerate(cats)}
    x = np.zeros((len(rows), width))
    dims = heads(size)
    y = np.zeros((len(rows), sum(dims) + size))
    vocab = set()
    for j, (q, g, rev) in enumerate(rows):
        if aug and j % 3 == 0:
            word = VOC[1][g[1]]
            q = q.replace(word, word[:-1] if j % 2 else word + word[-1])
        ids, tokens = features(q, seed, width)
        vocab.update(tokens)
        x[j] = np.bincount(ids, minlength=width)
        labels = [*g, g[3] ^ int(rev), int(rev), pos[g]]
        y[j, np.cumsum([0] + dims) + labels] = 1
    gram = x.T @ x
    gram.flat[:: width + 1] += 5
    w = np.linalg.solve(gram, x.T @ y).astype("f")
    occupied = int(np.count_nonzero(x.any(axis=0)))
    return w, dict(
        n=len(rows),
        allocated=w.size,
        nonzero=int(np.count_nonzero(w)),
        occupied=occupied,
        collision=1 - occupied / len(vocab),
        active=float(np.count_nonzero(x) / len(rows)),
        bytes=w.nbytes,
    )


class Model:
    def __init__(self, w, size, seed):
        self.seed = seed
        self.width = len(w)
        self.w = w
        self.cats = catalog(size)
        self.ends = np.cumsum(heads(size))
        self.indices = np.array(self.cats)
        active = np.flatnonzero(w.any(axis=1))
        self.map = np.full(len(w), -1)
        self.map[active] = np.arange(len(active))
        self.compact = w[active]

    def logits(self, q, compact=False, flat=False):
        ids, _ = features(q, self.seed, self.width)
        counts = np.bincount(ids, minlength=self.width)
        u = np.flatnonzero(counts)
        stop = None if flat else self.ends[-1]
        if compact:
            use = u[self.map[u] >= 0]
            return counts[use].astype("f") @ self.compact[self.map[use], :stop]
        return counts[u].astype("f") @ self.w[u, :stop]

    def slot(self, q, compact=False):
        z = self.logits(q, compact)
        return tuple(
            int(v.argmax()) for v in np.split(z[: self.ends[4]], self.ends[:4])
        )

    def routes(self, q):
        parts = np.split(self.logits(q, flat=True), self.ends)
        g = [int(v.argmax()) for v in parts]
        literal = tuple(g[:3] + [g[5], g[4]])
        rule = bool(re.search(r"\b(their|its|them|whose)\b", q.lower()))
        return dict(
            flat=self.cats[g[7]],
            slot=tuple(g[:5]),
            literal=literal,
            rule=inverse(literal) if rule else literal,
            role=inverse(literal) if g[6] else literal,
            reverse=g[6],
        )

    def ranking(self, q):
        parts = np.split(self.logits(q), self.ends[:5])
        scores = sum(z[self.indices[:, i]] for i, z in enumerate(parts[:5]))
        return [self.cats[j] for j in np.argsort(-scores, kind="stable")]

    def benchmark(self, q):
        start = now()
        a = self.slot(q)
        t = now()
        b = self.slot(q, True)
        end = now()
        check(a == b, "compact prediction drift")
        return a, [t - start, end - t]


def select(model, aug):
    scores = dict(flat=0, slot=0, repair=0, augment=0)
    for f in DEV:
        for i, g in enumerate(catalog(96)):
            q = reversal(f, g)
            bad = damage(q, i, True)
            pred = model.routes(q)
            for a in ("flat", "slot"):
                scores[a] += int(pred[a] == g)
            scores["repair"] += int(model.routes(repair(bad))["role"] == g)
            scores["augment"] += int(aug.routes(bad)["role"] == g)
    return scores
