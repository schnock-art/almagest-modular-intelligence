# SPDX-License-Identifier: MPL-2.0
"""Sealed panels and private, resumable E4.2 inference. No execution of generated text."""

import json, sys
from random import Random
from collections import Counter
from time import perf_counter
from m314_store import ROOT, digest, encode, save, read, exclusive, signature
from ld_local import DIR, SMALL, Q, engine
from ld_port import (
    TASK,
    DESC,
    LABELS,
    TEMPLATES,
    CODES,
    NUMERIC,
    evidence,
    deterministic,
    choose,
    execute,
)


def panel():
    rows = []
    for part in ("seal", "judges"):
        files = json.loads((ROOT / f"docs/l4d-{part}.json").read_text())
        for name, key in files.items():
            p = ROOT / "fixtures/l4d" / name
            if not p.exists():
                p = ROOT / "target" / name
            b = p.read_bytes()
            if digest(b) != key:
                raise ValueError("seal")
            if part == "seal":
                rows.extend((name[3], *r) for r in json.loads(b))
            else:
                for n, j in enumerate(json.loads(b)):
                    judges[n * 3 + int(name[-6])] = j
        if part == "seal":
            Random(751).shuffle(rows)
            judges = [None] * len(rows)
    counts = Counter()
    result = []
    for n, ((a, f, label, text), judge) in enumerate(zip(rows, judges, strict=True)):
        mode = "control" if f in ("stop", "continue") else f
        y = LABELS[mode].index(label)
        key = (a, f, y)
        counts[key] += 1
        result.append(
            dict(
                id=n,
                author=a,
                family=f,
                f=mode,
                text=text,
                y=y,
                judge=judge,
                rep=counts[key],
            )
        )
    assert len(counts) == 200 and set(counts.values()) == {6}
    return result


def dev():
    return [
        dict(id=i, author="dev", family=f, f=f, text=t, y=y, judge=y, rep=0)
        for i, (f, y, t) in enumerate(
            (f, y, t) for f, ls in TEMPLATES.items() for y, t in enumerate(ls)
        )
    ]


def paired():
    seen = set()
    rows = []
    for r in panel():
        if r["rep"] > 2:
            continue
        key = (r["f"], r["y"])
        r["probe"] = key not in seen
        seen.add(key)
        rows.append(r)
    assert len(seen) == 40
    return rows


def prompt(f, text, e, route):
    numeric = route in ("direct", "changed") and f in NUMERIC
    k = 4 if route in ("four", "free4") else 1
    alphabet = CODES[: len(DESC[f])]
    options = "; ".join(
        f"{letter}: {meaning}" for letter, meaning in zip(alphabet, DESC[f])
    )
    instruction = (
        "Calculate the requested numerical answer as an integer."
        if numeric
        else (
            "Rank four possible option letters, most likely first. Repetition permitted. Return a JSON array of four strings."
            if k == 4
            else "Return the single best option letter as a JSON string."
        )
    )
    context = TASK[f] + (". Exclude hub itself." if f == "graph" else "")
    s = f"Offline interpretation test. {context}. {instruction}\nOptions: {options}\nData: {json.dumps(e)}\nUtterance: {json.dumps(text)}\nOnly JSON, no explanation."
    code = dict(type="string", enum=list(alphabet))
    schema = (
        dict(type="integer")
        if numeric
        else dict(type="array", items=code, minItems=k, maxItems=k)
        if k == 4
        else code
    )
    return s, None if route.startswith("free") else schema, 64 if k == 4 else 32


def decode(r, f, route):
    count = 4 if route in ("four", "free4") else 1
    try:
        if r.get("error") or r["done_reason"] != "stop":
            raise ValueError
        x = json.loads(r["response"])
        if route in ("direct", "changed") and f in NUMERIC:
            if type(x) != int:
                raise ValueError
            return [x]
        codes = x if count == 4 else [x]
        if not isinstance(codes, list) or len(codes) != count:
            raise ValueError
        return [
            CODES.index(c)
            if isinstance(c, str) and len(c) == 1 and c in CODES[: len(DESC[f])]
            else None
            for c in codes
        ]
    except (TypeError, KeyError, ValueError):
        return [None] * count


def jobs(rows, name, development):
    for row in rows:
        f = row["f"]
        i = row["id"]
        if name == "cpu" and not row["probe"]:
            continue
        routes = ["single", "direct"] if name == "cpu" else ["single", "four", "direct"]
        if not development and name != "cpu" and row["probe"]:
            routes += ["free", "free4", "changed"]
        for route in Random(751 + i).sample(routes, len(routes)):
            e = evidence(f, 50000 + i + (10000 if route == "changed" else 0))
            yield i, f, route, prompt(f, row["text"], e, route)


def session(n, name, development=False, run=False):
    if not __debug__ or not n.isdigit() or not 1 <= int(n) <= 999:
        raise ValueError("run")
    tag = Q if name == "large" else SMALL
    mode = "cpu" if name == "cpu" else "gpu"
    folder = DIR / n / ("dev" if development else "main") / name
    rows = dev() if development else paired()
    paths = {}
    src = signature(["experiments/ld_" + s + ".py" for s in ("local", "port", "infer")])
    with exclusive(folder / "lock"):
        missing = []
        for i, f, route, args in jobs(rows, name, development):
            path = folder / f"{i}-{route}.bin"
            key = digest(encode([src, i, f, route, args, tag, mode]))
            paths[i, route] = (path, key)
            if not path.exists():
                missing.append((path, key, args))
        if run and missing:
            started = perf_counter()
            with engine(tag, mode, folder) as (call, meta):
                warm = call(*prompt("math", "Total X and Y", dict(X=3, Y=2), "single"))
                with (folder / "loads.jsonl").open("a") as file:
                    file.write(json.dumps([meta, warm]) + "\n")
                for path, key, args in missing:
                    if perf_counter() - started > 1500:
                        raise TimeoutError("session budget")
                    result = call(*args)
                    save(path, key, result)
            print(name, len(missing), round(perf_counter() - started, 2), flush=True)
        return {idx: read(path, key) for idx, (path, key) in paths.items()}


def lock(n):
    rows = dev()
    variants = ["lexical", "last", "scope"]

    def correct(m, r):
        return deterministic(r["f"], r["text"], m) == r["y"]

    det = max(variants, key=lambda m: sum(correct(m, r) for r in rows))
    stop = max(
        variants, key=lambda m: sum(correct(m, r) for r in rows if r["f"] == "control")
    )
    data = {m: session(n, m, True) for m in ("small", "large")}

    def get(m, r, route):
        return decode(data[m][r["id"], route], r["f"], route)

    def hit(m, r):
        return get(m, r, "single")[0] == r["y"]

    learned = max(data, key=lambda m: sum(hit(m, r) for r in rows))
    ranking = max(
        ("first", "plural", "assist"),
        key=lambda k: sum(
            choose(get(learned, r, "four"), deterministic(r["f"], r["text"], det), k)
            == r["y"]
            for r in rows
        ),
    )

    def score(m, r):
        if m == "det":
            return correct(det, r)
        if m == "direct":
            f = r["f"]
            v = get("large", r, "direct")[0]
            return v == (
                execute(f, r["y"], evidence(f, 50000 + r["id"]))
                if f in NUMERIC
                else r["y"]
            )
        return hit(m, r)

    routes = {
        f: max(
            ("det", "small", "large", "direct"),
            key=lambda m: sum(score(m, r) for r in rows if r["f"] == f),
        )
        for f in TASK
    }
    return dict(
        det=det,
        withdrawal=stop,
        learned=learned,
        ranking=ranking,
        routes=routes,
        hits={
            m: sum(score(m, r) for r in rows)
            for m in ("det", "small", "large", "direct")
        },
    )


if __name__ == "__main__":
    stage, n = sys.argv[1:]
    if stage == "dev":
        for m in ("small", "large"):
            session(n, m, True, True)
        print(lock(n))
    elif stage == "run":
        assert lock(n) == json.loads((ROOT / "docs/l4d-lock.json").read_text())
        for m in ("small", "large", "cpu"):
            session(n, m, False, True)
