# SPDX-License-Identifier: MPL-2.0
"""B2.3 private candidate collection. No training, admission or downloads."""

import argparse
import hashlib
import http.client
import json
import os
import random
import re
import shutil
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS = json.loads((ROOT / "docs/e42-models.json").read_text(encoding="utf8"))["models"]
MODELS = ("qwen2.5-coder:latest", "gemma3:4b")
DOMAINS = {
    "colour": "red blue green violet amber purple yellow white",
    "shape": "circle triangle square ellipse star hexagon rectangle pentagon",
    "count": "2 3 4 5 6 7 8 9",
    "word": "lune mivo teka nala zuni ravo bemi sola",
}
OPS = ("name", "ordinal", "exclude", "reject", "replace", "withdraw")
STYLES = ("terse", "polite", "informal", "hesitant", "conversational")
PILOT = (800, 200)
FULL = (15000, 3000)
BATCH = 5
OPTIONS = {"temperature": 0.8, "num_predict": 256, "num_ctx": 2048}
MAX_BYTES = 2**30
SERVER = "127.0.0.1"


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def request(path, timeout, payload=None):
    conn = http.client.HTTPConnection(SERVER, 11434, timeout=timeout)
    try:
        body = encode(payload).encode() if payload else None
        conn.request(
            "POST" if body else "GET",
            "/api/" + path,
            body,
            {"Content-Type": "application/json"},
        )
        resp = conn.getresponse()
        raw = resp.read(2**20 + 1)
        if resp.status != 200 or len(raw) > 2**20:
            raise RuntimeError(f"Ollama {path}: HTTP {resp.status} or oversized reply")
        return json.loads(raw)
    finally:
        conn.close()


def preflight():
    tags = request("tags", 10)["models"]
    for model in MODELS:
        if not any(
            t["name"] == model and t["digest"] == PINS[model]["digest"] for t in tags
        ):
            raise RuntimeError(
                f"Missing or changed {model}. Check local pins, no auto-pull."
            )
    return request("version", 10)["version"]


def task(index):
    domain = tuple(DOMAINS)[index % len(DOMAINS)]
    op = OPS[(index // 4) % len(OPS)]
    rng = random.Random(index + 230000)
    a, b, c = rng.sample(DOMAINS[domain].split(), 3)
    pos = rng.randrange(2)
    chosen, other = (a, b) if pos == 0 else (b, a)
    goal = {
        "name": f"select {chosen} explicitly by name",
        "ordinal": f"select option {pos + 1} by position only",
        "exclude": f"exclude {other} and take the other offered option",
        "reject": "reject both options without ending the conversation",
        "replace": f"request {c} instead of either offered option",
        "withdraw": "cancel the entire request and end the exchange",
    }[op]
    return {
        "domain": domain,
        "options": [a, b],
        "operation": op,
        "goal": goal,
        "value": c
        if op == "replace"
        else None
        if op in ("reject", "withdraw")
        else chosen,
        "style": STYLES[(index // 24) % len(STYLES)],
    }


def payload(model, index):
    t = task(index)
    prompt = (
        f"Assistant asks: Which {t['domain']} do you want, "
        f"{t['options'][0]} or {t['options'][1]}? "
        f"Write five different short {t['style']} English user replies. "
        f"Each reply must {t['goal']}. No additional requirements or commentary. "
        'Return one JSON object {"replies":["...","...","...","...","..."]}.'
    )
    return {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": dict(OPTIONS, seed=230000 + index),
    }


def screen(reply):
    if not isinstance(reply, dict) or reply.get("done") is not True:
        return []
    if reply.get("done_reason") == "length":
        return []
    try:
        obj = json.loads(reply.get("response", ""))
    except (ValueError, TypeError):
        return []
    lines = obj.get("replies") if isinstance(obj, dict) else None
    if not isinstance(lines, list) or len(lines) != BATCH:
        return []
    return [
        " ".join(unicodedata.normalize("NFKC", x).casefold().split())
        for x in lines
        if isinstance(x, str)
        and 0 < len(x.strip()) <= 180
        and re.search("[a-zA-Z0-9]", x)
    ]


def anchor(line, t):
    """Cheap lexical warning only. Passing does not imply meaning."""
    words = set(re.findall(r"\w+", line))
    op = t["operation"]
    if op in ("name", "replace"):
        return t["value"] in words
    if op == "exclude":
        return bool(words & (set(t["options"]) - {t["value"]}))
    if op == "ordinal":
        expected = (
            {"first", "former", "1", "1st", "one"}
            if t["value"] == t["options"][0]
            else {"second", "latter", "2", "2nd", "two"}
        )
        return bool(words & expected)
    return None


def connect(path, version=None):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS meta (id INTEGER PRIMARY KEY, config TEXT)")
    db.execute(
        "CREATE TABLE IF NOT EXISTS calls (model TEXT, idx INTEGER, goal TEXT, "
        "payload TEXT, raw TEXT, elapsed REAL, PRIMARY KEY(model,idx))"
    )
    if version is not None:
        config = encode(
            {
                "source": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "models": {m: PINS[m]["digest"] for m in MODELS},
                "ollama": version,
            }
        )
        db.execute("INSERT OR IGNORE INTO meta VALUES(1,?)", (config,))
        if db.execute("SELECT config FROM meta WHERE id=1").fetchone()[0] != config:
            raise RuntimeError(
                "Source, pins or runtime changed. Preserve this campaign."
            )
        db.commit()
    return db


def stats(db, model, limit):
    distinct = set()
    patterns = set()
    calls = valid = elapsed = checks = hits = 0
    for i, raw, duration in db.execute(
        "SELECT idx, raw, elapsed FROM calls WHERE model=? AND idx<?", (model, limit)
    ):
        calls += 1
        elapsed += duration
        lines = screen(json.loads(raw))
        valid += len(lines)
        t = task(i)
        tokens = DOMAINS[t["domain"]].split()
        for line in lines:
            matched = anchor(line, t)
            if matched is not None:
                checks += 1
                hits += int(matched)
            distinct.add(line)
            patterns.add(
                " ".join("@" if x in tokens else x for x in re.findall(r"\w+", line))
            )
    return {
        "model": model,
        "calls": calls,
        "requested": calls * BATCH,
        "usable_format": valid,
        "distinct_text": len(distinct),
        "masked_patterns": len(patterns),
        "anchor_checks": checks,
        "anchor_hits": hits,
        "seconds": round(elapsed, 2),
        "admitted": 0,
    }


def gate(db):
    for model, n in zip(MODELS, PILOT):
        s = stats(db, model, n)
        if (
            s["calls"] != n
            or s["usable_format"] < 0.85 * n * BATCH
            or not s["anchor_checks"]
            or s["anchor_hits"] < 0.70 * s["anchor_checks"]
            or s["masked_patterns"] < 0.05 * n * BATCH
        ):
            return False
    return True


def run(db, folder, limits, deadline):
    for model, n in zip(MODELS, limits):
        done = {
            r[0] for r in db.execute("SELECT idx FROM calls WHERE model=?", (model,))
        }
        bad = 0
        for i in range(n):
            if i in done:
                continue
            left = deadline - time.monotonic()
            if left < 2:
                print("Time budget reached. Resume with the same command.")
                return
            if i % 25 == 0:
                print(model, i, "/", n, flush=True)
            if (
                shutil.disk_usage(folder).free < 512 * 1024**2
                or sum(p.stat().st_size for p in folder.iterdir() if p.is_file())
                > MAX_BYTES
            ):
                raise RuntimeError("Storage guard reached")
            req = payload(model, i)
            start = time.monotonic()
            raw = request("generate", min(120, left), req)
            duration = time.monotonic() - start
            with db:
                db.execute(
                    "INSERT INTO calls VALUES(?,?,?,?,?,?)",
                    (model, i, encode(task(i)), encode(req), encode(raw), duration),
                )
            bad = 0 if screen(raw) else bad + 1
            if bad >= 5:
                raise RuntimeError(
                    "Five consecutive malformed batches. Inspect before resuming."
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("pilot", "overnight", "status", "check"))
    parser.add_argument("--hours", type=float, default=8)
    args = parser.parse_args()
    if not 0 < args.hours <= 24:
        parser.error("--hours must be positive and at most 24")
    folder = (
        Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Almagest" / "B23-school-1"
    ).resolve()
    if folder.is_relative_to(ROOT) or any(
        (p / ".git").exists() for p in (folder, *folder.parents)
    ):
        raise RuntimeError("Use private storage outside Git")
    print(folder)
    if args.mode == "check":
        print("Local pinned models available", preflight())
        return
    path = folder / "private.sqlite"
    if args.mode == "status":
        if not path.exists():
            print("No calls yet")
            return
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    else:
        folder.mkdir(exist_ok=True, parents=True)
        db = connect(path, preflight())
        deadline = time.monotonic() + args.hours * 3600
        run(db, folder, PILOT, deadline)
        if args.mode == "overnight" and gate(db):
            run(db, folder, FULL, deadline)
    for model, n in zip(MODELS, FULL):
        print(encode(stats(db, model, n)))
    print(
        "Pilot format/diversity/anchor gate:", gate(db), "All text remains quarantined."
    )
    db.close()


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        http.client.HTTPException,
        RuntimeError,
        sqlite3.Error,
        ValueError,
    ) as exc:
        sys.exit(
            f"{exc}. Check local Ollama and storage. Completed calls remain cached."
        )
