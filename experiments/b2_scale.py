# SPDX-License-Identifier: MPL-2.0
"""Disposable local scaling controls, separate from protected material."""

import tempfile, sqlite3, json, time, random
from pathlib import Path
import psutil
from b2_model import library
from b2_store import Store, pack
from b2_tasks import build, checked
from b2_score import run


def timed(fn):
    t = time.perf_counter()
    c = time.process_time()
    x = fn()
    return x, dict(
        wall=time.perf_counter() - t,
        cpu=time.process_time() - c,
        rss=psutil.Process().memory_info().rss,
    )


def scale():
    root = library()
    results = {}
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        d = Path(tmp)
        s = Store(d)

        def make(offline):
            with s.transaction():
                return build(s, 0, 10200, offline)

        a, results["store"] = timed(lambda: make(False))
        b, results["read"] = timed(lambda: make(True))
        assert a == b and not s.verify()
        s.close()
        results["db_bytes"] = (d / "library.sqlite3").stat().st_size

        def stream():
            for i in range(10200):
                yield checked(i // 2, i % 2)

        _, results["compute"] = timed(lambda: sum(bool(t) for t in stream()))
        p = d / "plain.jsonl"

        def lines():
            with p.open("xb") as f:
                for t in stream():
                    f.write(pack(t) + b"\n")

        _, results["write_lines"] = timed(lines)
        results["line_bytes"] = p.stat().st_size
        with p.open("rb") as f:
            n, results["read_lines"] = timed(
                lambda: sum(bool(json.loads(line)) for line in f)
            )
            assert n == 10200
        file = d / "scale.db"
        db = sqlite3.connect(file)
        db.execute("create table lite(id integer primary key,payload text)")
        old = 0
        for n in (10000, 100000, 1000000):

            def grow():
                with db:
                    db.executemany(
                        "insert into lite values(?,?)",
                        ((j, f"measurement-{j}") for j in range(old, n)),
                    )

            _, elapsed = timed(grow)
            picks = random.Random(552).sample(range(n), 1000)

            def probe():
                for j in picks:
                    assert (
                        db.execute(
                            "select payload from lite where id=?", (j,)
                        ).fetchone()[0]
                        == f"measurement-{j}"
                    )

            _, lookup = timed(probe)
            results[str(n)] = dict(
                increment=elapsed, bytes=file.stat().st_size, lookups=lookup
            )
            old = n
        db.close()
    s = Store(scope="regression")
    try:
        with s.transaction():
            r = run(s, draw="fresh", offline=True)
            results["batch_replay_s"] = r["seconds"]
            assert r["stats"]["raw_hit"] == 40
    finally:
        s.close()
    return results


if __name__ == "__main__":
    print(json.dumps(scale(), indent=2))
