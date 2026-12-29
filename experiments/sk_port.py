"""S1 simulated local roles. Only finite, in-memory declarative operands are admitted."""

from dataclasses import dataclass, replace, asdict
from time import perf_counter_ns as now
from a43_learn import execute
from m314_store import encode, digest

ARITY = {
    "literal": 1,
    "and": 2,
    "or": 2,
    "xor": 2,
    "all": 3,
    "any": 3,
    "vote": 3,
    "gate": 3,
    "bypass": 3,
    "if": 3,
}
ORDER = tuple(range(7))


def typed(code):
    if type(code) != tuple or len(code) != 2:
        return False
    op, args = code
    return (
        type(op) == str
        and op in ARITY
        and type(args) == tuple
        and len(args) == ARITY[op]
        and all(
            type(p) == tuple
            and len(p) == 2
            and type(p[0]) == int
            and p[0] in ORDER
            and type(p[1]) == bool
            for p in args
        )
        and len(set(p[0] for p in args)) == len(args)
    )


def identity(code):
    if not typed(code):
        raise ValueError("closed vocabulary")
    return digest(encode(("finite.v1", code)))


@dataclass(frozen=True)
class Manifest:
    code: tuple
    content: str
    origin: str
    revision: int = 1
    effect: str = "answer"
    scope: str = "bits7"
    disclosure: str = "local"


@dataclass(frozen=True)
class Passport(Manifest):
    schema: str = "s1.local.v1"
    lineage: tuple = ()
    ports: str = "7 booleans to boolean"
    unit: str = "bit"
    convention: str = "positive"
    order: tuple = ORDER
    dependency: str = "a43.v1"
    unresolved: tuple = ()
    limitations: str = "finite only"
    counterexamples: tuple = ()
    estimate: int = 3
    evidence: tuple = ()
    explanation: str = ""


def offer(code, origin="teacher", rich=True, **kwargs):
    cls = Passport if rich else Manifest
    return cls(code, identity(code), origin, **kwargs)


def inspect(p, dep, order):
    if type(p) not in (Manifest, Passport) or not typed(p.code):
        return "schema"
    if (
        type(p.origin) != str
        or not 0 < len(p.origin) <= 64
        or type(p.revision) != int
        or not 1 <= p.revision <= 100
    ):
        return "origin"
    if (
        p.scope != "bits7"
        or p.effect != "answer"
        or p.disclosure not in ("local", "share")
    ):
        return "scope"
    if p.content != identity(p.code):
        return "content"
    if dep != "a43.v1":
        return "dependency"
    if type(p) == Manifest:
        return "ok" if order == ORDER else "binding"
    if (
        p.schema != "s1.local.v1"
        or p.dependency != dep
        or p.ports != "7 booleans to boolean"
    ):
        return "contract"
    if p.unit != "bit" or p.convention != "positive" or p.order != order:
        return "binding"
    if type(p.estimate) != int or not len(p.code[1]) <= p.estimate <= 3:
        return "budget"
    if p.unresolved != () or p.counterexamples != () or p.limitations != "finite only":
        return "incomplete"
    if p.explanation not in ("", p.code[0]):
        return "explanation"
    if (
        type(p.lineage) != tuple
        or len(p.lineage) > 32
        or any(type(v) != str or not 0 < len(v) <= 64 for v in p.lineage)
    ):
        return "lineage"
    if type(p.evidence) != tuple or len(p.evidence) > 32:
        return "claims"
    for pair in p.evidence:
        if type(pair) != tuple or len(pair) != 2:
            return "claims"
        x, y = pair
        if type(x) != int or not 0 <= x < 128 or type(y) != int or y not in (0, 1):
            return "claims"
    return "ok"


@dataclass(frozen=True)
class Decision:
    principal: str
    instance: str
    host: str
    revision: int
    capability: str
    operation: str
    allowed: bool
    reason: str
    remaining: int
    until: int
    destination: str = "local"


class Host:
    def __init__(self, principal="operator", name="bench"):
        self.name = name
        self.principal = principal
        self.epoch = 1
        self.tick = 0
        self.grants = {}
        self.audit = []

    def grant(self, who, operation, cap, limit, ttl=10000):
        if (
            operation not in ("evaluate", "answer", "teach")
            or type(limit) != int
            or not 1 <= limit <= 4096
            or type(ttl) != int
            or not 1 <= ttl <= 10000
        ):
            raise ValueError("lease")
        self.grants[who, operation, cap] = [limit, self.tick + ttl, self.epoch]

    def revoke(self, who, operation, cap):
        self.grants.pop((who, operation, cap), None)

    def check(self, who, op, cap, cost=1):
        self.tick += 1
        v = self.grants.get((who, op, cap), [0, 0, -1])
        reason = (
            "stale or absent"
            if v[2] != self.epoch
            else "expired"
            if self.tick > v[1]
            else "limit"
            if type(cost) != int or cost < 1 or cost > v[0]
            else "permitted"
        )
        ok = reason == "permitted"
        if ok:
            v[0] -= cost
        self.audit.append(
            Decision(
                self.principal,
                who,
                self.name,
                self.epoch,
                cap,
                op,
                ok,
                reason,
                v[0],
                v[1],
            )
        )
        return ok


@dataclass(frozen=True)
class Validation:
    instance: str
    passport: str
    content: str
    context: tuple
    tests: tuple
    failures: tuple
    status: str
    elapsed_ns: int


def binding(p):
    return digest(encode(asdict(p)))


class Instance:
    def __init__(self, name, history, dep="a43.v1", order=ORDER):
        self.name = name
        self.history = history
        self.dep = dep
        self.order = order
        self.active = None
        self.prior = []
        self.audit = []
        self.environment = 1

    def private(self, x):
        return (x + self.history) % 17

    def context(self, h):
        return (
            self.name,
            self.dep,
            self.order,
            self.environment,
            h.name,
            h.epoch,
            h.principal,
        )

    def snapshot(self):
        return (self.name, self.history, self.active, tuple(self.prior))

    def restore(self, snapshot):
        if snapshot[:2] != (self.name, self.history):
            raise ValueError("wrong recipient")
        # An archived lesson returns to quarantine. Grants and validation are never read from it.
        self.active = None
        self.prior.clear()
        self.audit.append(("restored", "revalidation required"))
        return snapshot[2][0] if snapshot[2] else None

    def rollback(self):
        self.active = self.prior.pop() if self.prior else None
        self.audit.append(("rollback", self.active is not None))

    def suspend(self):
        self.environment += 1
        self.audit.append(("suspended", self.environment))

    def admit(self, p, host, checks):
        t = now()
        why = inspect(p, self.dep, self.order)
        if why != "ok":
            self.audit.append(("rejected", why))
            return False
        key = binding(p)
        self.audit.append(("quarantined", key))
        if not host.check(
            self.name,
            "evaluate",
            key,
            16 + (len(p.evidence) if type(p) == Passport else 0),
        ):
            self.audit.append(("rejected", "no evaluation grant"))
            return False
        before = self.context(host)
        if (
            type(checks) != tuple
            or len(checks) != 16
            or any(
                type(v) != tuple
                or len(v) != 2
                or type(v[0]) != int
                or not 0 <= v[0] < 128
                or type(v[1]) != int
                or v[1] not in (0, 1)
                for v in checks
            )
            or len({v[0] for v in checks}) != 16
        ):
            self.audit.append(("rejected", "evidence"))
            return False
        bad = tuple(x for x, y in checks if execute(p.code, x) != y)
        if type(p) == Passport and any(execute(p.code, x) != y for x, y in p.evidence):
            bad += ("donor contradiction",)
        record = Validation(
            self.name,
            key,
            p.content,
            before,
            checks,
            bad,
            "rejected" if bad else "validated",
            now() - t,
        )
        self.audit.append(record)
        if bad:
            return False
        self.prior.append(self.active)
        self.active = (p, record)
        return True

    def use(self, h, x=None, op="answer"):
        if self.active is None or op not in ("answer", "teach"):
            return None
        p, v = self.active
        if (
            self.context(h) != v.context
            or v.passport != binding(p)
            or v.status != "validated"
        ):
            return None
        if op == "teach" and p.disclosure != "share":
            return None
        if op == "answer" and (type(x) != int or not 0 <= x < 128):
            return None
        if not h.check(self.name, op, v.passport):
            return None
        if op == "teach":
            if type(p) != Passport or len(p.lineage) >= 32:
                return None
            return replace(
                p, origin=self.name, lineage=p.lineage + (p.origin,), evidence=()
            )
        return execute(p.code, x)


def factory(name, history, **kwargs):
    return Instance(name, history, **kwargs)


def local(w, h, p, checks, allow=True):
    if allow:
        h.grant(
            w.name,
            "evaluate",
            binding(p),
            16
            + (
                len(p.evidence)
                if type(p) == Passport and type(p.evidence) == tuple
                else 0
            ),
        )
    return w.admit(p, h, checks)
