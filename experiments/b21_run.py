# SPDX-License-Identifier: MPL-2.0
"""B2.1 campaign. One durable response per transaction, no remote services."""

import argparse, sys, time, json, sqlite3, shutil
from contextlib import contextmanager
from collections import Counter
from b2_model import library, PINS
from b2_store import Store, Miss
from b2_generate import Queue
from b21_tasks import WEIGHTS, task, request
from b21_summary import Summary, usage, write


def plan(c, block, summary, counters):
    # Award weighted deficit credits at each paired allocation.
    templates = []
    for j in range(8):
        arm = ["fixed", "directed"][j % 2]
        w = {
            f: WEIGHTS[f]
            / (1 + (len(summary.seen["family/" + f]) / 8 if arm == "directed" else 0))
            for f in c["families"]
        }
        for f in w:
            counters[arm + f] += w[f] / sum(w.values())
        f = max(w, key=lambda f: counters[arm + f])
        counters[arm + f] -= 1
        for v in range(2):
            seq = counters[f]
            counters[f] += 1
            t = task(f, seq, c["seed"])
            draw = block * 16 + ((j * 2 + v + block) % 16)
            sizes = [1, c["batch"]] if c["batch"] > 1 else [1]
            if (j + v + block) % 2:
                sizes.reverse()
            for k in sizes:
                templates.append(dict(family=f, task=t, draw=draw, k=k, arm=arm))
    models = c["models"][:: (-1 if block % 2 else 1)]
    return dict(
        jobs=[dict(job, model=m) for m in models for job in templates],
        counters=dict(counters),
    )


def replay(s, summary):
    start = time.perf_counter()
    n = 0
    s.allow()
    for (ident,) in s.db.execute(
        "select id from nodes where kind='b21-call' order by rowid"
    ):
        d = s.read(ident)
        rid = d["parents"][0]
        job = d["request"]
        raw = s.read(rid)
        if job["number"] != n:
            raise ValueError("order")
        if raw["request"] != job_request(job):
            raise ValueError("identity")
        summary.add(job, raw["value"], rid)
        n += 1
    summary.read_seconds = time.perf_counter() - start
    return n


def job_request(job):
    return request(job["task"], job["model"], job["k"], job["seed"], job["draw"])


@contextmanager
def lease(p):
    db = sqlite3.connect(p / "campaign.lock", timeout=0)
    try:
        db.execute("begin exclusive")
        yield
    finally:
        db.close()


def state(s):
    return json.loads(
        s.db.execute("select body from b21_state where id=1").fetchone()[0]
    )


def persist(s, d):
    s.db.execute("insert or replace into b21_state values(1,?)", (json.dumps(d),))


def configure(s, opts):
    file = s.path / "campaign.json"
    s.allow()
    s.db.execute(
        "create table if not exists b21_state(id integer primary key,body text)"
    )
    if s.db.execute("select count(*) from b21_state").fetchone()[0]:
        d = state(s)
        if not opts.resume and not opts.offline:
            raise ValueError("existing campaign requires -Resume")
        for k, v in vars(opts).items():
            if k in d["config"] and v is not None and v != d["config"][k]:
                raise ValueError("resume configuration mismatch")
        if json.loads(file.read_bytes()) != d["config"]:
            raise ValueError("manifest mismatch")
        return d
    if (
        opts.offline
        or file.exists()
        or any(
            f.name not in ("campaign.lock", "campaign.lock-journal", "library.sqlite3")
            for f in s.path.iterdir()
        )
        or s.db.execute("select count(*) from nodes").fetchone()[0]
    ):
        raise ValueError("dedicated empty directory required")
    c = config(opts)
    d = dict(config=c, elapsed=0, cache={}, calls=0, reason="prepared")
    write(file, c)
    persist(s, d)
    return d


def config(opts):
    defaults = dict(
        seconds=1800,
        maximum=1000,
        storage=1_000_000_000,
        models=["small", "large"],
        batch=4,
        families=list(WEIGHTS),
        seed=5521,
        checkpoint=50,
    )
    defaults.update(
        {k: v for k, v in vars(opts).items() if k in defaults and v is not None}
    )
    c = defaults
    for group, allowed in (("models", PINS), ("families", WEIGHTS)):
        if (
            not c[group]
            or set(c[group]) - set(allowed)
            or len(set(c[group])) != len(c[group])
        ):
            raise ValueError("invalid selection")
    for k, limit in dict(
        seconds=86400,
        maximum=500000,
        storage=100_000_000_000,
        batch=4,
        seed=2000000000,
        checkpoint=5000,
    ).items():
        if not 1 <= c[k] <= limit:
            raise ValueError("bounds")
    return dict(
        **c,
        version="B21/1",
        pins={m: PINS[m]["model"]["digest"] for m in c["models"]},
        purpose="private local evaluation only",
        created=int(time.time()),
    )


def execute(s, d, opts):
    p = s.path
    c = d["config"]
    if c["version"] != "B21/1" or any(
        PINS[m]["model"]["digest"] != digest for m, digest in c["pins"].items()
    ):
        raise ValueError("pin change")
    stop = p / "pause.request"
    if not opts.offline:
        stop.unlink(missing_ok=True)
    summary = Summary()
    n = replay(s, summary)
    if n != d["calls"]:
        raise ValueError("checkpoint mismatch")
    stats = Counter(d["cache"])
    if opts.offline:
        if s.verify():
            raise ValueError("damaged records quarantined")
        summary.save(p, c, d["elapsed"], d["reason"], stats, final=True)
        return
    if not n and not opts.offline:
        summary.save(p, c, d["elapsed"], "starting", stats)
    summary.read_seconds = 0
    start = time.monotonic()
    previous = d["elapsed"]

    def elapsed():
        return previous + time.monotonic() - start

    saved = summary.by["all"]["slots"]
    counters = Counter()
    width = 16 * (2 if c["batch"] > 1 else 1) * len(c["models"])
    block = n // width
    if block:
        counters.update(s.get("b21-plan", dict(block=block - 1))[1]["counters"])
    q = None
    reason = "interrupted"
    job = None
    try:
        while summary.by["all"]["slots"] < c["maximum"]:
            if stop.exists():
                reason = "paused"
                break
            remaining = c["seconds"] - elapsed()
            if remaining <= 0:
                reason = "time-limit"
                break
            if (
                usage(p) + 8_000_000 >= c["storage"]
                or shutil.disk_usage(p).free < 256_000_000
            ):
                reason = "storage-limit"
                break
            if n // width != block or job is None:
                block = n // width
                _, schedule = s.get(
                    "b21-plan",
                    dict(block=block),
                    lambda: plan(c, block, summary, counters),
                )
                counters = Counter(schedule["counters"])
            job = dict(schedule["jobs"][n % width], number=n, seed=c["seed"])
            if job["k"] > c["maximum"] - summary.by["all"]["slots"]:
                job["draw"] += 10000000
            job["k"] = min(job["k"], c["maximum"] - summary.by["all"]["slots"])
            req = job_request(job)
            for attempt in range(3):
                if (
                    q is None
                    or q.model != job["model"]
                    or q.left <= 0
                    or time.monotonic() - q.start >= q.seconds
                ):
                    if q:
                        q.close()
                    q = Queue(
                        s,
                        job["model"],
                        5000,
                        min(28800, c["seconds"] - elapsed()),
                        retain_aborts=True,
                    )
                try:
                    if elapsed() >= c["seconds"]:
                        raise TimeoutError
                    before = s.stats["calls"]
                    rid, raw = q.request(req)
                    break
                except (RuntimeError, OSError, ConnectionError) as error:
                    q.close()
                    q = None
                    stats["failures"] += 1
                    if attempt == 2 or elapsed() >= c["seconds"] or stop.exists():
                        raise RuntimeError("worker unavailable") from error
                    stats["retries"] += 1
                    time.sleep(1 + attempt)
            stats["executed" if s.stats["calls"] > before else "reused"] += 1
            decisions = summary.add(job, raw, rid)
            n += 1
            d.update(elapsed=elapsed(), calls=n, cache=dict(stats), reason="running")
            with s.transaction():
                s.get(
                    "b21-call",
                    job,
                    lambda: dict(validation=1, decisions=decisions),
                    [rid],
                )
                persist(s, d)
            if summary.by["all"]["slots"] - saved >= c["checkpoint"] or n == 1:
                summary.save(p, c, elapsed(), "running", stats, job)
                saved = summary.by["all"]["slots"]
        else:
            reason = "completed"
    except KeyboardInterrupt:
        reason = "interrupted"
    except Exception:
        reason = "failed"
        raise
    finally:
        if q:
            q.close()
        d = state(s)
        d.update(reason=reason, elapsed=elapsed(), cache=dict(stats))
        persist(s, d)
        if d["calls"] != n or reason in ("interrupted", "failed"):
            summary = Summary()
            replay(s, summary)
            summary.read_seconds = 0
        if s.db.execute("pragma quick_check").fetchone()[0] != "ok":
            raise ValueError("integrity")
        if reason == "completed" and s.verify():
            raise ValueError("damaged records quarantined")
        summary.save(p, c, d["elapsed"], reason, stats, job, True)


def main(args):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    for k in ["seconds", "maximum", "storage", "batch", "seed", "checkpoint"]:
        parser.add_argument("--" + k, type=int)
    for k in ["models", "families"]:
        parser.add_argument("--" + k, type=lambda s: s.lower().split(","))
    for k in ["resume", "offline", "dry"]:
        parser.add_argument("--" + k, action="store_true")
    a = parser.parse_args(args)
    if a.dry:
        print(json.dumps(config(a)))
        return
    p = library(a.root)
    with lease(p):
        if not (p / "campaign.json").exists():
            if a.offline or any(
                x.name not in ("campaign.lock", "campaign.lock-journal")
                for x in p.iterdir()
            ):
                raise ValueError("use a dedicated new campaign directory")
            config(a)
        elif not (p / "library.sqlite3").is_file():
            raise ValueError("missing library")
        s = Store(p)
        try:
            execute(s, configure(s, a), a)
        finally:
            s.close()


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as e:
        print(
            json.dumps(
                dict(
                    error=type(e).__name__,
                    detail=str(e)
                    if type(e) in (ValueError, RuntimeError, Miss)
                    else "Check exclusive access, storage, model pins and permissions.",
                )
            ),
            file=sys.stderr,
        )
        sys.exit(1)
