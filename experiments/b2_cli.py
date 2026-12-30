# SPDX-License-Identifier: MPL-2.0
"""Local-only benchmark access. Print counts and handles, never payloads."""

import argparse, json, re, sys, time, uuid
from collections import Counter
from pathlib import Path
from b2_store import Store, Miss, Damage, key
from b2_model import ROOT, intention
from b2_generate import generate, Queue
from b2_tasks import build
from b2_quality import normal, accept
from b2_score import solve


def index(s):
    s.allow()
    return dict(
        s.db.execute(
            "select kind,count(*) from nodes where scope=? group by kind", (s.scope,)
        )
    )


def reserve(s, start, count, registry=None):
    # Tombstones precede construction. Failure can waste a range, never release one.
    import sqlite3, os
    from b2_model import library

    s.allow()
    if s.scope != "protected" or start < 100000:
        raise PermissionError("protected scope and unused range required")
    root = library(
        registry
        or Path(os.getenv("LOCALAPPDATA", Path.home())) / "Almagest" / "retirements"
    )
    db = sqlite3.connect(root / "b2.sqlite3")
    try:
        with db:
            db.execute("create table if not exists retired(token text primary key)")
            for i in range(start, start + count):
                if 500000 <= i < 500008:
                    raise PermissionError("pilot overlap")
                db.execute("insert into retired values(?)", (key(["valve", i]),))
    except sqlite3.IntegrityError as exc:
        raise PermissionError("retired range") from exc
    finally:
        db.close()
    return panel(s, start, count)


def panel(s, start, count):
    """Reserve new source worlds for an OOD family, or block exact/relabelled reuse."""
    from ld_infer import panel as historical

    if s.scope != "protected":
        raise PermissionError("protected partition required")
    retired = {normal(r["text"]) for r in historical()}
    probe = set(
        "in conduit count downstream valves before the first closed one".split()
    )
    for other in retired:
        terms = set(re.findall("[a-z]+", other))
        if len(probe & terms) / len(probe | terms) >= 0.65:
            raise PermissionError("near retired wording")
    if start < 100000:
        raise ValueError("use new worlds >=100000")
    ids = []
    with s.transaction():
        for i in range(start, start + count):
            family = ["valve-chain", i]
            s.group(family)
            if s.db.execute(
                "select 1 from events where id=? and event='sealed'", (key(family),)
            ).fetchone():
                raise PermissionError("retired world")
            text = (
                f"In conduit {i}, count downstream valves before the first closed one."
            )
            if normal(text) in retired:
                raise PermissionError("wording overlap")
            for v in range(2):
                n = 2 + i % 9
                states = (
                    [True] * (n - v)
                    + [False]
                    + [True] * v
                    + [bool(int(bit)) for bit in bin(i)[2:]]
                )
                t = dict(
                    public=dict(text=text, evidence=states),
                    intent="prefix",
                    reference=states.index(False),
                    permissions=[],
                    source="valve/2",
                )
                assert sum(states[: n - v]) == t["reference"]
                ids.append(s.get("protected", dict(family=family, v=v), lambda: t)[0])
            s.event(key(family), "sealed")
        return s.get(
            "manifest",
            dict(start=start, count=count, source="valve/2"),
            lambda: dict(count=len(ids)),
            ids,
        )[0]


def inspect(s, i):
    d = s.read(i)
    return dict(
        created_ns=d["stamp"],
        fields=sorted(d["request"]),
        parents=d["parents"][:10],
        total=len(d["parents"]),
        children=s.db.execute(
            "select count(*) from links where parent=?", (i,)
        ).fetchone()[0],
    )


def varieties(s, a):
    if a.count % a.batch:
        raise ValueError("count must be a multiple of batch")
    groups = range(a.start, a.start + a.count // a.batch)
    if any(1000 <= i < 1100 or 1200 <= i < 1208 for i in groups):
        raise PermissionError("retired")
    ids = []
    seen = set()
    templates = set()
    accepted = parsed = 0
    with Queue(s, a.model, a.calls, a.seconds, a.offline) as q:
        for i in groups:
            _, _, words, bindings = generate(q, i, a.batch, a.style, a.draw)
            op, x, y = intention(i)
            ref = dict(op=op, x=x, y=y)

            def compute():
                calc = x + y if op == "add" else x * y
                independent = sum((x, y)) if op == "add" else sum([y] * x)
                if calc != independent:
                    raise ValueError("arithmetic")
                return dict(answer=calc, operation="A" if op == "add" else "B")

            ref_id, _ = s.get("reference", dict(version=1, **ref), compute)
            for j, t in enumerate(words):
                parsed += int(bool(t))
                status = "quarantined" if t else "rejected"
                if accept(i, t):
                    accepted += 1
                    token = (i, normal(t))
                    status = "duplicate" if token in seen else "controlled"
                    seen.add(token)
                    templates.add(re.sub("[0-9]+", "N", token[1]))
                ids.append(
                    s.get(
                        "admission",
                        dict(rule=1, status=status),
                        lambda: status,
                        [bindings[j], ref_id],
                    )[0]
                )
            q.progress(a.count // a.batch)
    with s.transaction():
        handle = s.get(
            "collection",
            dict(
                batch=a.batch,
                start=a.start,
                count=a.count,
                style=a.style,
                model=a.model,
                draw=a.draw,
            ),
            lambda: dict(accepted=accepted, unique=len(seen)),
            ids,
        )[0]
    return dict(
        handle=handle,
        parsed=parsed,
        accepted=accepted,
        distinct=len(seen),
        shapes=len(templates),
    )


def score(s, a):
    offline = a.op in ("rescore", "reparse", "replay") or a.offline
    if a.op == "hardware" and offline:
        raise ValueError("fresh required")
    tally = Counter()
    ids = []
    with Queue(s, a.model, a.calls, a.seconds, offline) as q:
        for i in s.read(a.id)["parents"][: a.count]:
            admission = s.read(i)
            if admission["value"] != "controlled":
                continue
            row = s.read(admission["parents"][0])
            t = row["value"]["text"]
            j = row["request"]["group"]
            if not accept(j, t):
                raise Damage("admission")
            ref = "A" if intention(j)[0] == "add" else "B"
            if len(admission["parents"]) > 1:
                checked = s.read(admission["parents"][1])
                op, x, y = intention(j)
                if checked["value"] != {
                    "operation": ref,
                    "answer": x + y if op == "add" else x * y,
                }:
                    raise Damage("reference")
            ident, v = solve(
                q, dict(text=t), ref, a.draw, a.evaluator, a.parser, a.op == "replay"
            )
            ids.extend([i, ident])
            tally["issued"] += v["issued"]
            tally["correct"] += v["ok"]
            tally["total"] += 1
    if not ids:
        raise Miss("no eligible items in range")
    h = s.get(
        "assessment",
        dict(
            collection=a.id,
            count=a.count,
            solver=a.model,
            draw=a.draw,
            parser=a.parser,
            evaluator=a.evaluator,
        ),
        None if a.op == "replay" else lambda: dict(tally),
        ids,
    )[0]
    return dict(handle=h, **tally)


def action(s, a):
    op = a.op
    if op == "prune":
        if a.confirm != "PURGE-WITHDRAWN":
            try:
                return dict(preview=s.purge(False), eligible=True)
            except PermissionError:
                return dict(preview=index(s), eligible=False)
        return dict(purged=s.purge(True))
    if op == "withdraw":
        if a.confirm != "WITHDRAW-LIBRARY":
            raise PermissionError("explicit library withdrawal required")
        s.withdraw()
        return dict(withdrawn=True)
    s.allow()
    if op in ("status", "size", "list"):
        return dict(
            counts=index(s),
            bytes=(s.path / "library.sqlite3").stat().st_size,
            handles=[
                i
                for (i,) in s.db.execute(
                    "select id from nodes where scope=? and kind in ('manifest','collection','assessment') order by stamp desc limit 10",
                    (s.scope,),
                )
            ],
        )
    if op == "explain":
        row = s.read(a.id)
        kind = s.db.execute("select kind from nodes where id=?", (a.id,)).fetchone()[0]
        if kind != "raw":
            return inspect(s, a.id)
        from b2_model import spec

        req = row["request"]
        new = spec(
            a.model,
            req["prompt"],
            req["schema"],
            (req["seed"] - req["draw"] + a.draw) % 2147483647
            if req["temperature"]
            else req["seed"],
            a.draw,
            bool(req["temperature"]),
        )
        changed = sorted(k for k in new if new[k] != req[k])
        n = s.db.execute(
            "with recursive deps(id) as (select child from links where parent=? union select child from links join deps on parent=deps.id) select count(*) from deps",
            (a.id,),
        ).fetchone()[0]
        return dict(changed=changed, affected=n if changed else 0, prior_preserved=True)
    if op in ("inspect", "dependencies"):
        return inspect(s, a.id)
    if op in ("verify", "audit", "validate"):
        return dict(damaged=s.verify())
    if op == "partition":
        return dict(handle=reserve(s, a.start, a.count))
    if op == "generate" or op == "expand":
        with s.transaction():
            return dict(handle=build(s, a.start, a.count, a.offline))
    if op in ("word", "resume"):
        return varieties(s, a)
    if op in ("infer", "rescore", "reparse", "replay", "hardware"):
        return score(s, a)
    if op == "diversity":
        words = []
        for i in s.read(a.id)["parents"]:
            d = s.read(i)
            if d["value"] == "controlled":
                words.append(s.read(d["parents"][0])["value"]["text"])
        return dict(
            distinct=len(set(words)),
            normalised=len(set(map(normal, words))),
            templates=len(set(re.sub("[0-9]+", "N", normal(t)) for t in words)),
        )
    raise ValueError("unknown action")


def main(args):
    p = argparse.ArgumentParser(
        description="Private B2 synthetic research. Use a collection handle for inference and replay.",
        epilog="generate expand word resume infer replay reparse rescore hardware partition list inspect diversity validate economics gallery status size dependencies explain verify prune",
    )
    p.add_argument("op")
    p.add_argument("id", nargs="?")
    for k in ("root", "confirm"):
        p.add_argument("--" + k)
    for k, v in dict(scope="development", model="small", style="typed").items():
        p.add_argument("--" + k, default=v)
    for k, v in dict(
        start=0,
        count=34,
        batch=1,
        calls=500,
        seconds=1200,
        parser=1,
        evaluator=1,
        draw=0,
    ).items():
        p.add_argument("--" + k, type=int, default=v)
    for k in ("offline", "fresh", "dry-run"):
        p.add_argument("--" + k, action="store_true")
    a = p.parse_args(args)
    if a.op in ("infer", "replay", "reparse", "rescore", "hardware") and not any(
        v == "--count" or v.startswith("--count=") for v in args
    ):
        a.count = 50000
    if a.op == "economics":
        print(
            json.dumps(
                json.loads((ROOT / "docs/b2-results.json").read_bytes())["language"][
                    "forecast"
                ]
            )
        )
        return
    if a.op == "gallery":
        from b2_gallery import show

        print(json.dumps(show(path=a.root)))
        return
    if (
        a.model not in ("small", "large")
        or a.style not in ("typed", "chat", "scene", "free", "menu")
        or a.batch not in (1, 4)
        or a.start < 0
        or not 1 <= a.count <= 50000
        or not 0 <= a.calls <= 5000
        or not 1 <= a.seconds <= 28800
    ):
        raise ValueError("limits")
    if a.scope not in ("development", "regression", "protected", "calibration"):
        raise PermissionError("unapproved source")
    if a.scope == "protected" and a.op in ("word", "resume", "generate", "expand"):
        raise PermissionError("use partition")
    if a.dry_run and (a.op != "prune" or a.confirm):
        raise ValueError("preview only")
    if a.op == "hardware" or a.fresh:
        if a.offline or a.op not in ("hardware", "word", "infer"):
            raise ValueError("fresh")
        a.draw = uuid.uuid4().int
        print(json.dumps(dict(draw=a.draw)), flush=True)
    start = time.perf_counter()
    cpu = time.process_time()
    s = Store(a.root, a.scope)
    try:
        result = action(s, a)
        print(
            json.dumps(
                dict(
                    result=result,
                    stats=s.stats,
                    wall_s=time.perf_counter() - start,
                    cpu_s=time.process_time() - cpu,
                    worker=s.worker,
                )
            )
        )
        if result.get("damaged"):
            raise SystemExit(1)
    finally:
        s.close()


if __name__ == "__main__":
    try:
        main(sys.argv[2:])
    except Exception as e:
        print(
            json.dumps(
                dict(
                    error=type(e).__name__,
                    reason=str(e)
                    if isinstance(e, (Miss, Damage))
                    else "check scope, configuration, budget and local prerequisites",
                )
            ),
            file=sys.stderr,
        )
        sys.exit(1)
