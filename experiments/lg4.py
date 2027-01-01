# SPDX-License-Identifier: MPL-2.0
"""Local, inert lexical lessons. All execution terminates in integer totals."""

import json
import re
from collections import Counter, defaultdict


def pack(x):
    return json.dumps(
        x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode()


def require(ok, message="invalid lesson"):
    if not ok:
        raise ValueError(message)


def shape(row):
    require(type(row) is list and 2 <= len(row) <= 9)
    op, *args = row
    if op == "flower":
        require(
            len(args) == 2
            and args[0] in ("red", "blue", "yellow", "purple")
            and type(args[1]) is int
            and 3 <= args[1] <= 12
        )
        return []
    require(op in ("group", "square", "ring"))
    for edge in args:
        require(
            type(edge) is list
            and len(edge) == 2
            and type(edge[0]) is str
            and type(edge[1]) is int
            and 1 <= edge[1] <= 8
        )
    if op == "square":
        require(len(args) == 1 and args[0][1] == 4)
    if op == "ring":
        require(len(args) == 2 and args[0][1] == 1 and args[1][1] >= 3)
    return args


def combine(row, read):
    edges = shape(row)
    if not edges:
        return Counter({row[1]: 1, row[1] + " petals": row[2]})
    result = Counter()
    for name, n in edges:
        for key, v in read(name).items():
            result[key] += n * v
    require(sum(result.values()) <= 10**9, "expansion")
    return result


def recursive(rows, q):
    fuel = 50000

    def visit(k, path=()):
        nonlocal fuel
        fuel -= 1
        require(
            fuel >= 0 and k in rows and k not in path and len(path) < 24, "unresolved"
        )
        return combine(rows[k], lambda x: visit(x, path + (k,)))

    return combine(q, visit)


class Graph:
    def __init__(self, rows):
        require(0 < len(rows) <= 10000)
        self.rows = {
            k: [v[0], *(x.copy() if isinstance(x, list) else x for x in v[1:])]
            if type(v) is list and v
            else v
            for k, v in rows.items()
        }
        self.users = defaultdict(set)
        self.cache = {}
        self.depth = {}
        for k in rows:
            require(re.fullmatch(r"\w{1,64}", k))
            for x, _ in shape(rows[k]):
                self.users[x].add(k)
        for k in rows:
            self.read(k)

    def read(self, k, path=()):
        require(
            k in self.rows and k not in path and len(path) < 24, "missing or cyclic"
        )
        if k not in self.cache:
            row = self.rows[k]
            value = combine(row, lambda x: self.read(x, path + (k,)))
            self.depth[k] = 1 + max((self.depth[x] for x, _ in shape(row)), default=0)
            require(self.depth[k] <= 24)
            self.cache[k] = value
        return self.cache[k]

    def serve(self, q):
        return combine(q, self.read)

    def closure(self, roots, reverse=False):
        seen = set()
        todo = list(roots)
        while todo:
            k = todo.pop()
            if k in seen:
                continue
            seen.add(k)
            todo.extend(
                self.users.get(k, ())
                if reverse
                else [x for x, _ in shape(self.rows[k])]
            )
        return seen

    def repair(self, k, row, full=False):
        require(self.rows[k][0] == row[0] == "flower")
        shape(row)
        touched = set(self.rows) if full else self.closure([k], True)
        self.rows[k] = row.copy()
        for x in touched:
            del self.cache[x]
        for x in sorted(touched):
            self.read(x)
        return len(touched)


class Ledger:
    def __init__(self, rows, forms):
        self.forms = forms
        self.history = [(0, Graph(rows), "import", "Iris")]
        self.evidence = []
        self.doubts = set()

    def resolve(self, word):
        senses = self.forms.get(word, [])
        require(len(senses) == 1, "unknown or ambiguous")
        require(senses[0] in self.history[-1][1].rows, "revoked")
        return senses[0]

    def at(self, t, known=None):
        return next(
            g for start, g, _, _ in reversed(self.history[:known]) if start <= t
        )

    def event(self, kind, k, row, source, t=0):
        rows = self.history[-1][1].rows.copy()
        require(k in rows and source)
        if kind in ("observe", "uncertain"):
            self.evidence.append((kind, k, row, source, t))
            if kind == "uncertain":
                self.doubts.add(k)
            return
        if kind == "rollback":
            rows = self.history[row][1].rows
        elif kind == "revoke":
            for x in self.history[-1][1].closure([k], True):
                del rows[x]
        elif kind == "subtype":
            require(k + "_variant" not in rows)
            rows[k + "_variant"] = row
        else:
            require(kind in ("change", "correct"))
            rows[k] = row
        self.history.append((t if kind == "change" else 0, Graph(rows), kind, source))


def lesson(g, roots, local, mode, origin="Iris"):
    needed = g.closure(roots)
    if mode == "full":
        keys = set(g.rows)
    elif mode == "root":
        keys = set(roots)
    elif mode == "recursive":
        keys = needed
    elif mode == "selective":
        keys = needed - local.keys()
    else:
        raise ValueError(mode)
    require(
        all(local[k] == g.rows[k] for k in needed.intersection(local)),
        "local meaning differs",
    )
    return pack([1, origin, {k: g.rows[k] for k in keys}])


def accept(packet, local):
    require(len(packet) <= 2**20)
    version, origin, rows = json.loads(packet)
    require(version == 1 and origin in ("Iris", "Linden") and type(rows) is dict)
    require(all(k not in local or local[k] == v for k, v in rows.items()), "conflict")
    return Graph({**local, **rows})


def correction(current, base, proposed, witness, allowed, conflict):
    return (
        allowed
        and not conflict
        and current == base
        and witness == proposed
        and proposed != current
    )


# Finite flower grid, including wildcard rules and one rare exception.
GRID = [(c, n) for c in ("red", "blue", "purple") for n in range(5, 9)]
RULES = list(
    dict.fromkeys(
        tuple(i for i, (c, n) in enumerate(GRID) if a in (None, c) and b in (None, n))
        for a in (None, "red", "blue", "purple")
        for b in (None, 5, 6, 7, 8)
    )
) + [(0, 1, 2, 3, 11)]


def identify(target, policy, rng, limit=12, exclude=None):
    pool = RULES.copy()
    unseen = [i for i in range(len(GRID)) if i != exclude]
    trace = []
    while len(pool) > 1 and unseen and len(trace) < limit:
        if policy == "active":
            x = min(
                unseen, key=lambda i: abs(len(pool) - 2 * sum(i in r for r in pool))
            )
        elif policy == "random":
            x = rng.choice(unseen)
        elif policy == "task":
            x = max(
                unseen,
                key=lambda i: (
                    GRID[i][0] == "red" and 0 < sum(i in r for r in pool) < len(pool),
                    -abs(len(pool) - 2 * sum(i in r for r in pool)),
                ),
            )
        elif policy == "frequency":
            x = max(unseen, key=lambda i: sum(i in r for r in pool))
        elif policy == "positive":
            possible = [i for i in unseen if i in target]
            if not possible:
                break
            x = possible[0]
        else:
            x = unseen[0]
        unseen.remove(x)
        trace.append([x, x in target])
        pool = [r for r in pool if (x in r) == (x in target)]
    return pool, trace


def chain(target, policy, query, rng):
    current = target
    sizes = []
    scores = []
    for generation in range(1, 17):
        if policy == "english":
            packet = "; ".join(
                f"a {GRID[i][0]} flower with {GRID[i][1]} petals" for i in current
            ).encode()
            current = tuple(
                GRID.index((m[1], int(m[2])))
                for item in packet.decode().split("; ")
                if (
                    m := re.fullmatch(
                        r"a (red|blue|purple) flower with ([5-8]) petals", item
                    )
                )
            )
            require(current in RULES)
        elif policy == "dictionary":
            packet = pack(
                {
                    "category": [str(i) for i in current],
                    **{str(i): GRID[i] for i in current},
                }
            )
            index = json.loads(packet)
            current = tuple(GRID.index(tuple(index[key])) for key in index["category"])
            require(current in RULES)
        elif policy == "structured":
            packet = pack([1, current])
            version, values = json.loads(packet)
            require(version == 1 and tuple(values) in RULES)
            current = tuple(values)
        else:
            _, trace = identify(current, policy, rng, 5, query)
            packet = pack(trace)
            pool = [
                r for r in RULES if all((x in r) == y for x, y in json.loads(packet))
            ]
            # Conservative recipient generalizes only common positives.
            current = tuple(i for i in range(12) if pool and all(i in r for r in pool))
        require(len(packet) <= 4096)
        sizes.append(len(packet))
        if generation in (1, 2, 4, 8, 16):
            scores.append(int((query in current) == (query in target)))
    return scores, sum(sizes)


def describe(key, row):
    if row[0] == "flower":
        return f"A {key} is a {row[1]} flower with {row[2]} petals."
    require(row[0] == "group")
    return f"A {key} contains " + " and ".join(f"{n} {x}" for x, n in row[1:]) + "."


def grammar(sentences):
    rows = {}
    for s in sentences:
        m = re.fullmatch(r"A (\w+) is a (\w+) flower with (\d+) petals\.", s)
        if m:
            key, row = m[1], ["flower", m[2], int(m[3])]
        else:
            m = re.fullmatch(r"A (\w+) contains (.+)\.", s)
            require(m is not None, "unsupported sentence")
            key, row = m[1], ["group"]
            for term in m[2].split(" and "):
                part = re.fullmatch(r"(\d+) (\w+)", term)
                require(part is not None)
                row.append([part[2], int(part[1])])
        require(key not in rows or rows[key] == row, "competing definitions")
        shape(row)
        rows[key] = row
    return rows
