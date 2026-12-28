"""Finite O1 ports. Only trusted generators provide content to publication."""

import csv
import io
import json
import os
import re
import tempfile
from collections import deque
from pathlib import Path

from m314_store import ROOT, digest, encode

HOME = ROOT / "target/o1"
FIELDS = "schema goal status rows frame evidence revision provenance assumptions alternatives restrictions".split()
ROW = "id value unit interval relation".split()
MANIFEST = dict(
    schema="o1.v1",
    implementation=1,
    fields=FIELDS,
    row=ROW,
    sources=["synthetic", "bounded English"],
    destination="target/o1",
    effect="create once",
    audience="local researcher",
    formats=["csv", "json", "txt", "svg"],
    bytes=65536,
    marks=64,
    pixels=256,
    repairs=2,
    characters=256,
    environment="M4+resvg-py==0.6.0 private NTFS",
)
PIN = digest(encode(MANIFEST))


def guard():
    if (
        digest(encode(MANIFEST)) != PIN
        or HOME.resolve() != HOME
        or HOME.parent.resolve() != HOME.parent
    ):
        raise ValueError("contract or directory changed")


def destination(name):
    guard()
    if not re.fullmatch(
        r"[a-z][a-z0-9-]{0,48}\.(csv|json|txt|svg)", name
    ) or re.fullmatch(r"con|prn|aux|nul|(?:com|lpt)[0-9]", name.split(".")[0]):
        raise ValueError("unauthorised destination")
    path = HOME / name
    if path.is_symlink() or path.resolve() != path:
        raise ValueError("redirect")
    return path


def permit(name, revision):
    path = destination(name)
    if path.exists():
        raise FileExistsError(name)
    return (PIN, name, revision)


def publish(ticket, blob, current):
    pin, name, rev = ticket

    def check():
        if ticket != permit(name, current()) or not 0 < len(blob) <= 65536:
            raise ValueError("stale or oversized")

    check()
    HOME.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=HOME, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(blob)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        check()
        os.link(tmp, HOME / name)
    finally:
        tmp.unlink(missing_ok=True)
    return (HOME / name).read_bytes()


def result(kind, k=1):
    xs = [-3 * k, 2 * k, 7 * k]
    data = {
        "panel": [
            ("A", 16200, "mC", [16150, 16250], None),
            ("B", 35600, "mC", [35550, 35650], None),
            ("delta", 19400, "mC", [19300, 19500], "abs(B-A)"),
        ],
        "table": [(str(i), x, "1", None, None) for i, x in enumerate(xs)],
        "objects": [
            (p["id"], p, "table unit", None, None)
            for p in json.loads((ROOT / "fixtures/language.json").read_bytes())[
                "objects"
            ]
        ],
        "graph": [
            ("a", -k, "weight", None, "a->b"),
            ("b", 2 * k, "weight", None, "b->a"),
        ],
        "document": [
            ("page1", [-k, 2 * k, 5, 8], "px", None, "xywh"),
            ("page2", None, "px", None, "missing"),
        ],
        "resource": [
            ("work", k, "ns/task", [0, 2 * k], "package0"),
            ("energy", None, "J/task", None, "unavailable"),
        ],
        "function": [(str(x), x**3, "1", None, "x^3") for x in xs],
        "statistics": [
            ("mean", sum(xs) / 3, "1", None, "sample"),
            ("min", min(xs), "1", None, "sample"),
        ],
        "trace": [
            ("read", k, "ns", None, None),
            ("compute", 3 * k, "ns", None, "after read"),
        ],
    }
    rows = [dict(zip(ROW, r)) for r in data[kind]]
    return dict(
        schema="o1.v1",
        goal=kind,
        status="partial" if any(r["value"] is None for r in rows) else "resolved",
        rows=rows,
        frame={"objects": "table", "document": "page upper-left y down"}.get(
            kind, "scalar"
        ),
        evidence=digest(encode(rows)),
        revision=1,
        provenance=["synthetic", kind, k],
        assumptions="exact JSON numbers as recorded, closed bounds where supplied",
        alternatives=[],
        restrictions="fixture only",
    )


def plan(kind, sink, mode="search", prior=()):
    if (
        kind
        not in "table panel objects graph document resource function statistics trace".split()
    ):
        return ()
    if sink not in ("csv", "json", "txt"):
        return ()
    start = "source/" + kind
    end = "bytes/" + sink
    edges = [
        (start, "report"),
        ("report", "table"),
        ("report", "tree"),
        ("report", "lines"),
        ("table", "bytes/csv"),
        ("tree", "bytes/json"),
        ("lines", "bytes/txt"),
    ]
    if mode == "fixed" and (kind, sink) not in (("panel", "csv"), ("objects", "json")):
        return ()
    if mode == "cache":
        return (
            prior
            if prior
            and prior[0] == start
            and prior[-1] == end
            and all(e in edges for e in zip(prior, prior[1:]))
            else ()
        )
    if mode in ("fixed", "authored"):
        return (start, "report", dict(csv="table", json="tree", txt="lines")[sink], end)
    queue = deque(
        [
            (start, "report")
            if mode == "adapt" and prior[1:2] == ("report",)
            else (start,)
        ]
    )
    while queue:
        p = queue.popleft()
        if p[-1] == end:
            return p
        queue.extend(p + (b,) for a, b in edges if p[-1] == a)
    return ()


def direct(d, sink):
    if (
        set(d) != set(FIELDS)
        or len(d["rows"]) > 64
        or any(set(r) != set(ROW) for r in d["rows"])
    ):
        raise ValueError("schema")
    if sink == "json":
        return encode(d)
    if sink == "txt":
        return "\n".join(
            f"{key}: {json.dumps(v, ensure_ascii=True)}" for key, v in d.items()
        ).encode()
    if sink != "csv" or not d["rows"]:
        raise ValueError("no faithful conversion")
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(ROW + ["metadata"])
    meta = {k: v for k, v in d.items() if k != "rows"}
    for r in d["rows"]:
        w.writerow(["j:" + encode(v).decode() for v in [*(r[k] for k in ROW), meta]])
    return buf.getvalue().encode()


def execute(d, p):
    if not p or p != plan(d["goal"], p[-1][6:], "cache", p):
        raise ValueError("no compatible route")
    if (
        list(d) != FIELDS
        or d["schema"] != "o1.v1"
        or not 1 <= len(d["rows"]) <= 64
        or any(list(r) != ROW for r in d["rows"])
    ):
        raise ValueError("incompatible report")
    if p[2] == "tree":
        return encode({k: d[k] for k in FIELDS})
    if p[2] == "lines":
        lines = [k + ": " + json.dumps(d[k], allow_nan=False) for k in FIELDS]
        return "\n".join(lines).encode()
    meta = {k: d[k] for k in FIELDS if k != "rows"}
    table = [list(r.values()) + [meta] for r in d["rows"]]
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(ROW + ["metadata"])
    writer.writerows([["j:" + encode(v).decode() for v in row] for row in table])
    return stream.getvalue().encode()


def consume(blob, sink, d):
    def unique(items):
        if len(dict(items)) != len(items):
            raise ValueError("duplicate")
        return dict(items)

    def parse(x):
        return json.loads(x, object_pairs_hook=unique)

    try:
        if sink == "json":
            out = parse(blob)
        elif sink == "txt":
            out = unique(
                [
                    (k, parse(v))
                    for k, v in (l.split(": ", 1) for l in blob.decode().splitlines())
                ]
            )
        elif sink == "csv":
            reader = csv.reader(io.StringIO(blob.decode(), newline=""), strict=True)
            keys = next(reader)
            if keys != "id value unit interval relation metadata".split():
                return False
            rows = []
            for cells in reader:
                if len(cells) != 6 or any(not c.startswith("j:") for c in cells):
                    return False
                *vals, meta = map(lambda c: parse(c[2:]), cells)
                if rows and meta != out:
                    return False
                out = meta
                rows.append(dict(zip(keys, vals)))
            if not rows or "rows" in out:
                return False
            out["rows"] = rows
        else:
            return False
        return json.dumps(out, sort_keys=True) == json.dumps(d, sort_keys=True) and len(
            {r["id"] for r in out["rows"]}
        ) == len(out["rows"])
    except (ValueError, TypeError, KeyError, StopIteration, csv.Error, RecursionError):
        return False
