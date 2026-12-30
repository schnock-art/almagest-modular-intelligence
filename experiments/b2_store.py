# SPDX-License-Identifier: MPL-2.0
"""Immutable keyed JSON, one transaction per expensive completion."""

import sqlite3, json, zlib, hashlib, time
from collections import Counter
from contextlib import contextmanager
from b2_model import library


def pack(x):
    return json.dumps(
        x, sort_keys=True, allow_nan=False, separators=(",", ":")
    ).encode()


def key(x):
    return hashlib.sha256(pack(x)).hexdigest()


PARTS = "development calibration regression protected independent external human training".split()
POLICY = dict(
    source="B2/1 synthetic",
    terms="docs/b2-protocol.md",
    storage=True,
    evaluation=True,
    training=False,
    transfer=False,
    publish=False,
    retention="local until withdrawal",
    expiry=None,
)


class Miss(Exception):
    pass


class Damage(Exception):
    pass


class Store:
    def __init__(self, path=None, scope="development", policy=None):
        if scope not in PARTS or scope == "training":
            raise PermissionError("partition")
        self.path = library(path)
        self.db = sqlite3.connect(
            self.path / "library.sqlite3", isolation_level=None, timeout=180
        )
        self.scope = scope
        self.policy = dict(POLICY if policy is None else policy)
        self.stats = Counter()
        self.worker = Counter()
        if self.db.execute("pragma user_version").fetchone()[0] not in (0, 1):
            raise ValueError("schema")
        self.db.executescript("""
  pragma secure_delete=on;
  create table if not exists nodes(id text primary key,scope text,kind text,stamp integer,body blob,checksum text,status text);
  create index if not exists bytype on nodes(scope,kind);
  create table if not exists links(child text,parent text,primary key(child,parent));
  create index if not exists parents on links(parent);
  create table if not exists groups_(family text primary key,scope text);
  create table if not exists withdrawn(policy text primary key);
  create table if not exists events(stamp integer,scope text,id text,event text);
  pragma user_version=1;
  """)

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        if self.db.in_transaction:
            yield
            return
        self.db.execute("begin immediate")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def allow(self):
        p = self.policy
        if (
            p != POLICY
            or self.db.execute(
                "select 1 from withdrawn where policy=?", (key(p),)
            ).fetchone()
        ):
            raise PermissionError("rights")

    def withdraw(self):
        self.allow()
        self.db.execute(
            "insert or ignore into withdrawn values(?)", (key(self.policy),)
        )

    def group(self, lineage):
        self.allow()
        ident = key(lineage)
        self.db.execute(
            "insert or ignore into groups_ values(?,?)", (ident, self.scope)
        )
        if (
            self.db.execute(
                "select scope from groups_ where family=?", (ident,)
            ).fetchone()[0]
            != self.scope
        ):
            raise PermissionError("lineage overlap")

    def identify(self, kind, request, parents=()):
        return key([1, self.scope, self.policy, kind, request, list(parents)])

    def read(self, ident, seen=None):
        self.allow()
        seen = set() if seen is None else seen
        row = self.db.execute(
            "select kind,body,checksum,status,stamp from nodes where id=? and scope=?",
            (ident, self.scope),
        ).fetchone()
        if not row:
            raise Miss("absent or different partition")
        kind, blob, check, status, stamp = row
        if status != "ok":
            raise Damage("quarantined")
        try:
            b = zlib.decompress(blob)
            data = json.loads(b)
            if (
                key(data) != check
                or self.identify(kind, data["request"], data["parents"]) != ident
                or data["stamp"] != stamp
                or set(data["parents"])
                != {
                    r[0]
                    for r in self.db.execute(
                        "select parent from links where child=?", (ident,)
                    )
                }
            ):
                raise ValueError
        except (ValueError, KeyError, zlib.error, TypeError) as e:
            raise Damage("invalid record") from e
        seen.add(ident)
        for p in data["parents"]:
            if p not in seen:
                self.read(p, seen)
        return data

    def event(self, i, action):
        self.db.execute(
            "insert into events values(?,?,?,?)",
            (time.time_ns(), self.scope, i, action),
        )

    def get(self, kind, request, create=None, parents=()):
        i = self.identify(kind, request, parents)
        with self.transaction():
            try:
                data = self.read(i)
            except Miss:
                self.stats[kind + "_miss"] += 1
                if create is None:
                    raise Miss(kind + " missing for exact configuration")
                for p in parents:
                    self.read(p)
                value = create()
                self.allow()
                data = dict(
                    request=request,
                    value=value,
                    parents=list(parents),
                    stamp=time.time_ns(),
                )
                self.db.execute(
                    "insert into nodes values(?,?,?,?,?,?,?)",
                    (
                        i,
                        self.scope,
                        kind,
                        data["stamp"],
                        zlib.compress(pack(data)),
                        key(data),
                        "ok",
                    ),
                )
                self.db.executemany(
                    "insert into links values(?,?)", [(i, p) for p in set(parents)]
                )
                self.stats[kind + "_new"] += 1
            else:
                self.stats[kind + "_hit"] += 1
            self.event(i, "access")
        return i, data["value"]

    def verify(self):
        self.allow()
        if self.db.execute("pragma integrity_check").fetchone()[0] != "ok":
            raise Damage("database")
        bad = 0
        with self.transaction():
            for (i,) in self.db.execute(
                "select id from nodes where scope=?", (self.scope,)
            ):
                try:
                    self.read(i)
                except (Damage, Miss):
                    self.db.execute(
                        "update nodes set status='damaged' where id=?", (i,)
                    )
                    bad += 1
        return bad

    def purge(self, confirm=False):
        if self.policy != POLICY:
            raise PermissionError("policy")
        if not self.db.execute(
            "select 1 from withdrawn where policy=?", (key(self.policy),)
        ).fetchone():
            raise PermissionError("only withdrawn libraries")
        with self.transaction():
            n = self.db.execute("select count(*) from nodes").fetchone()[0]
            if confirm:
                for table in ("links", "events", "nodes"):
                    self.db.execute("delete from " + table)
            return n
