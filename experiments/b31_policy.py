"""Controller interface accepts task type, private exploration schedule and requested clusters only."""

import statistics
from collections import Counter, deque
from b31_world import stream

RATES = (1, 2, 5, 10, 20, 50)
ARMS = [
    "never",
    "permanent",
    "confidence",
    "floor",
    "adaptive",
    "value",
    "always",
    "direct",
    "smooth",
    "age",
    "robust",
    "confirm",
] + [p + str(r) for p in ("random", "period") for r in RATES]


def schedule(name, n, seed):
    rng = stream(seed, "agent")
    if name.startswith(("period", "random")):
        k = round(n * int(name[6:]) / 100)
        if name.startswith("random"):
            return set(rng.sample(range(n), k))
        phase = rng.random()
        return {int((i + phase) * n / k) for i in range(k)}
    return (
        {i for i in range(n) if rng.random() < 0.02}
        if name in ("floor", "adaptive", "value")
        else set()
    )


def decode(dom, refs, direct=False):
    if not refs:
        return None
    if dom == "art":
        return refs[0] if direct else Counter(refs).most_common(1)[0][0]

    # Invert low/middle reference equations. Discard potentially saturated high values.
    def estimate(row):
        values = [row[0] / 4, (row[1] - 40) / 8.8]
        if row[2] < 119:
            values.append((row[2] - 90) / 14.8)
        return statistics.median(values)

    x = estimate(refs[0]) if direct else statistics.median(map(estimate, refs))
    return min(3, max(0, x))


def bucket(age):
    return 0 if age == 0 else 1 if age <= 4 else 2 if age <= 20 else 3


class Agent:
    def __init__(self, dom, policy, n, seed, history=(1, 40)):
        self.dom, self.policy = dom, policy
        self.schedule = schedule(policy, n, seed)
        self.events, self.exposure = history
        self.last = None
        self.action = 0
        self.trail = deque(maxlen=5)
        self.revisions = 0
        self.pending = None

    def risk(self):
        return min(0.5, max(0.0005, (self.events + 0.5) / (self.exposure + 1)))

    def request(self, i, kind):
        p = self.policy
        if p == "never":
            return False
        if p.startswith(("period", "random")):
            return i in self.schedule
        if self.last is None:
            return True
        age = i - self.last
        if p == "permanent":
            return False
        if p in ("direct", "always"):
            return True
        if p == "age":
            return age >= 20
        if p == "confirm":
            return self.pending is not None or age >= 20
        if p in ("smooth", "robust"):
            return age >= 5
        if p == "confidence":
            return self.disagree
        if p == "floor":
            return self.disagree or i in self.schedule
        loss = 1 - (1 - self.risk()) ** age
        sensitivity = (
            {"threshold": 0.35, "relative": 0.7}.get(kind, 1) if p == "value" else 1
        )
        return loss * sensitivity >= 0.32 or i in self.schedule

    def update(self, i, refs):
        x = decode(self.dom, refs, self.policy == "direct")
        self.disagree = False
        if x is None:
            return False
        changed = abs(x - self.action) > 0.45
        if self.last is not None:
            gap = i - self.last
            self.events = 0.98 * self.events + int(changed)
            self.exposure = 0.98 * self.exposure + gap
            self.revisions += int(changed)
        if self.dom == "art":
            self.disagree = len(set(refs)) > 1
        else:
            self.disagree = max(r[0] for r in refs) - min(r[0] for r in refs) > 3
        self.trail.append((i, x))
        if self.policy == "confirm":
            if changed and (self.pending is None or abs(self.pending - x) > 0.45):
                self.pending = x
                return False
            self.pending = None
        if self.policy == "smooth":
            if self.dom == "measure":
                x = 0.55 * x + 0.45 * self.action
            else:
                x = Counter(v for _, v in reversed(self.trail)).most_common(1)[0][0]
        self.action = x
        self.last = i
        return changed

    def confidence(self, i, cal):
        age = i - self.last if self.last is not None else i + 1
        hazard = self.risk()
        q = cal[bucket(age)]
        # Shrink learned age-bin reliability toward a bounded change model.
        return max(
            0.01, min(0.99, 0.75 * q + 0.25 * (0.25 + 0.7 * (1 - hazard) ** age))
        )
