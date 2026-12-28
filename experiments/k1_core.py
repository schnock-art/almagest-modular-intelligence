"""Local K1 numerical operators. Labels enter fit and validation explicitly."""

import os

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[name] = "1"
import numpy as np
from m314_store import digest, encode
from dataclasses import dataclass


def rng(seed, role):
    return np.random.default_rng(int(digest(encode(["ami.k1.v1", seed, role])), 16))


def sample(domain, r, n):
    if domain == "layout":
        x = r.uniform(-1, 1, (n, 4))
        y = np.stack([x[:, 0] > x[:, 2], x[:, 1] > x[:, 3]], 1)
    elif domain == "meter":
        x = r.normal(size=(n, 6))
        y = np.stack([x[:, 0] + 0.6 * x[:, 1] > 0, x[:, 2] > x[:, 3]], 1)
    elif domain == "counts":
        x = r.poisson(2, (n, 4)).astype(float)
        y = np.stack([x[:, 0] > x[:, 1], x[:, 2] > x[:, 3]], 1)
    else:
        raise ValueError(domain)
    return x, y


def squared(x, c):
    return np.maximum(0, (x * x).sum(1)[:, None] + (c * c).sum(1) - 2 * (x @ c.T))


def unit(x):
    norms = np.linalg.norm(x, axis=1, keepdims=True)
    if np.any(norms <= 1e-12) or not np.isfinite(norms).all():
        raise ValueError("undefined direction")
    return x / norms


@dataclass(frozen=True)
class Encoder:
    centers: np.ndarray
    offset: np.ndarray
    mask: np.ndarray

    def __call__(self, x):
        return (
            np.exp(-squared(x * self.mask, self.centers) / (2 * x.shape[1]))
            - self.offset
        )

    def version(self):
        return digest(
            b"rbf-v1"
            + encode(self.centers.shape)
            + self.centers.tobytes()
            + self.offset.tobytes()
            + self.mask.tobytes()
        )


def learn(x, r, d=16, mask=None):
    mask = np.ones(x.shape[1]) if mask is None else mask
    x = x * mask
    c = x[r.choice(len(x), d, replace=False)].copy()
    for _ in range(12):
        group = squared(x, c).argmin(1)
        for j in range(d):
            members = x[group == j]
            if len(members):
                c[j] = members.mean(0)
    offset = np.exp(-squared(x, c) / (2 * x.shape[1])).mean(0)
    return Encoder(c, offset, mask)


def relative(x, a, metric="cos"):
    if not len(a):
        raise ValueError("anchors required")
    if metric == "cos":
        return unit(x) @ unit(a).T
    if metric == "center":
        c = a.mean(0)
        return unit(x - c) @ unit(a - c).T
    if metric == "distance":
        return np.sqrt(squared(x, a))
    if metric == "norm":
        return np.sqrt(squared(unit(x), unit(a)))
    if metric == "rank":
        v = relative(x, a)
        return v.argsort(axis=1, kind="stable").argsort(axis=1, kind="stable") / len(a)
    raise ValueError(metric)


def fit(x, y, reg=0.1):
    # Affine ridge, unpenalised intercept.
    mu = x.mean(0)
    z = x - mu
    target = 2.0 * y - 1
    w = np.linalg.solve(
        z.T @ z + reg * np.eye(x.shape[1]), z.T @ (target - target.mean(0))
    )
    return w, target.mean(0) - mu @ w


def apply(model, z):
    w, b = model
    return z @ w + b


def score(pred, y):
    return float(np.mean((pred > 0) == y))


def diversity(x, k):
    z = unit(x)
    chosen = [0]
    dist = np.full(len(x), np.inf)
    while len(chosen) < k:
        dist = np.minimum(dist, 1 - z @ z[chosen[-1]])
        dist[chosen] = -np.inf
        chosen.append(int(dist.argmax()))
    return chosen


def setup(domain, seed, d=16):
    def draw(label, n):
        return sample(domain, rng(seed, label), n)

    a = learn(draw("school-a", 512)[0], rng(seed, "init-a"))
    b = learn(draw("school-b", 512)[0], rng(seed, "init-b"), d)
    x, y = draw("donor", 384)
    u, v = draw("local", 384)
    return a, b, x, y, u, v, draw("pool", 256)[0]
