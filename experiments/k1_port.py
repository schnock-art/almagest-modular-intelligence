"""Bounded local connection with pinned ordered observations. No remote import."""

from dataclasses import dataclass
from k1_core import np, digest, encode, relative, apply, score, fit, unit


def ids(x):
    return tuple(digest(encode(list(row.shape)) + row.tobytes()) for row in x)


def fingerprint(*arrays):
    return digest(b"".join(encode(a.shape) + a.tobytes() for a in arrays))


@dataclass(frozen=True)
class Offer:
    task: str
    donor: str
    recipient: str
    anchors: tuple
    solver: str
    binding: str
    training: str
    schema: str = "k1.cosine.v1"


def offer(task, a, b, x, h, c, source):
    return Offer(
        task, a.version(), b.version(), ids(x), fingerprint(*h), fingerprint(c), source
    )


class Slot:
    def __init__(self, task, b, local):
        self.task = task
        self.encoder = b
        self.private = local
        self.installed = None

    def certify(self, ticket, observations, h, c, val, labels, provenance):
        if ticket.schema != "k1.cosine.v1" or ticket.task != self.task:
            return "scope"
        if (
            not provenance
            or not ticket.training
            or not ticket.donor
            or provenance == ticket.training
        ):
            return "provenance"
        if self.encoder.version() != ticket.recipient:
            return "revision"
        if (
            not 1 <= len(ticket.anchors) <= 256
            or len(set(ticket.anchors)) != len(ticket.anchors)
            or ids(observations) != ticket.anchors
        ):
            return "order"
        if fingerprint(*h) != ticket.solver or fingerprint(c) != ticket.binding:
            return "binding"
        if len(val) != 128 or labels.shape != (128,) or labels.dtype != np.bool_:
            return "insufficient"
        if len(set(ids(val))) != 128 or set(ids(val)).intersection(ticket.anchors):
            return "provenance"
        if (
            h[0].shape != (len(ticket.anchors), 2)
            or h[1].shape != (2,)
            or not all(np.isfinite(v).all() for v in (*h, c))
        ):
            return "binding"
        if not np.array_equal(self.encoder(observations), c):
            return "encoding"
        z = self.encoder(val)
        pred = apply(h, relative(z, c))[:, 0]
        if not np.isfinite(pred).all() or score(pred, labels) < 0.85:
            return "validation"
        self.installed = ticket, tuple(a.copy() for a in h), c.copy()
        return "accepted"

    def predict(self, x):
        z = self.encoder(x)
        native = apply(self.private, z)
        if self.installed is None:
            return native
        t, h, c = self.installed
        if (
            self.encoder.version() != t.recipient
            or fingerprint(*h) != t.solver
            or fingerprint(c) != t.binding
        ):
            raise ValueError("stale connection")
        native[:, 0] = apply(h, relative(z, c))[:, 0]
        return native

    def rollback(self):
        self.installed = None


def relative_head(z, y, c, metric="cos"):
    return fit(relative(z, c, metric), y)


def adapter(a, b, kind):
    # Fit from recipient codes b to donor codes a.
    u = b.mean(0)
    v = a.mean(0)
    x = b - u
    y = a - v
    if kind == "linear":
        w = np.linalg.lstsq(x, y, rcond=1e-10)[0]
    elif kind == "ridge":
        w = np.linalg.solve(x.T @ x + 0.1 * np.eye(x.shape[1]), x.T @ y)
    elif kind == "orthogonal":
        left, _, right = np.linalg.svd(x.T @ y, full_matrices=False)
        w = left @ right
    else:
        raise ValueError(kind)
    return w, v - u @ w


def active(a, b, pool, z, y, donor, diagnostics):
    # Only already paired points enter the adapter. Local screening has a cost.
    local = b(pool)
    norm = unit(local)
    result = {}
    for policy in ("fixed", "diverse", "disagree", "boundary"):
        chosen = list(range(8))
        acquired = list(a(pool[:8]))
        records = []
        stop = None
        for k in range(8, 17):
            ca = np.array(acquired)
            cb = local[chosen]
            h = relative_head(z, y, ca)
            pred = apply(h, relative(local, cb))[:, 0]
            entry = dict(indices=chosen.copy())
            if k in diagnostics:
                q, l = diagnostics[k]
                entry["validation"] = score(apply(h, relative(b(q), cb))[:, 0], l[:, 0])
                if stop is None and (entry["validation"] >= 0.875 or k == 16):
                    stop = k
            if k < 16:
                if policy == "disagree":
                    approx = apply(adapter(ca, cb, "ridge"), local)
                    priority = abs(pred - apply(donor, approx)[:, 0])
                elif policy == "boundary":
                    priority = 1 / (1 + abs(pred))
                elif policy == "diverse":
                    priority = 1 - (norm @ norm[chosen].T).max(1)
                else:
                    priority = -np.arange(len(local), dtype=float)
                priority[chosen] = -np.inf
                i = int(priority.argmax())
                entry.update(next=i, proxy=float(priority[i]), shadow=stop is not None)
                chosen.append(i)
                acquired.append(a(pool[i : i + 1])[0])
            records.append(entry)
        result[policy] = dict(stop=stop, records=records)
    return result
