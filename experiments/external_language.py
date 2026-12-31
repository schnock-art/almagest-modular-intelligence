# SPDX-License-Identifier: MPL-2.0
"""Pinned original text archives and private, split-specific group indices."""

import argparse, csv, hashlib, json, os, re, shutil, sqlite3, sys, tarfile, tempfile, time
from pathlib import Path
from urllib.request import urlopen
from b1_registry import FILES, CACHE, ROOT
from b2_store import key
from b2_model import library

PINS = json.loads((ROOT / "docs/external-pins.json").read_bytes())
LICENSE = {
    "tm1": "CC BY 4.0",
    "tm4": "CC BY 4.0",
    "sgd": "CC BY-SA 4.0",
    "massive": "CC BY 4.0",
    "gsm8k": "MIT",
}
URL = "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz"
ETAG = "51e0da2a3ff7a016f109e1d1b4306e93-3"
LANGS = ("en-US", "de-DE", "es-ES")


def sources(name):
    if name == "gsm8k":
        for f, (url, _, length, check) in FILES.items():
            if f.startswith("gsm8k-"):
                yield f, url, length, check
    else:
        pin = PINS[name]
        for f, (length, check) in pin["files"].items():
            yield f, pin["base"] + f, length, check
        if name == "massive":
            yield "massive-1.1.tar.gz", URL, 40251390, ETAG


def verify(data, size, check):
    if len(data) != size:
        raise ValueError("size")
    sha = hashlib.sha256(data).hexdigest()
    if check == ETAG:
        parts = [
            hashlib.md5(data[j : j + 17179870]).digest()
            for j in range(0, size, 17179870)
        ]
        result = hashlib.md5(b"".join(parts)).hexdigest() + "-" + str(len(parts))
    elif len(check) == 40:
        result = hashlib.sha1(f"blob {size}\0".encode() + data).hexdigest()
    else:
        result = sha
    if result != check:
        raise ValueError("checksum")
    return sha


def acquire(folder, entry, offline):
    f, url, size, check = entry
    path = folder / f
    if path.exists():
        return verify(path.read_bytes(), size, check)
    path.parent.mkdir(parents=True, exist_ok=True)
    if f.startswith("gsm8k-") and (CACHE / f).is_file():
        data = (CACHE / f).read_bytes()
    elif offline:
        raise FileNotFoundError
    else:
        for attempt in range(3):
            try:
                with urlopen(url, timeout=90) as r:
                    if r.status != 200 or not r.url.startswith("https://"):
                        raise ValueError("response")
                    data = r.read(size + 1)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2**attempt)
    sha = verify(data, size, check)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, path)
    return sha


def massive(path):
    seen = set()
    with tarfile.open(path, "r|gz") as archive:
        for member in archive:
            base = Path(member.name).name
            if base not in [lang + ".jsonl" for lang in LANGS]:
                continue
            if base in seen or not member.isfile() or member.size > 100_000_000:
                raise ValueError("member")
            seen.add(base)
            with archive.extractfile(member) as stream:
                for line, b in enumerate(stream, 1):
                    if not b.strip():
                        continue
                    d = json.loads(b)
                    if (
                        d["locale"] + ".jsonl" != base
                        or not d["utt"]
                        or not d["intent"]
                    ):
                        raise ValueError("locale")
                    yield (
                        d["partition"],
                        str(d["id"]),
                        d["locale"],
                        "human-source"
                        if base == "en-US.jsonl"
                        else "crowd-localisation",
                        base,
                        line,
                    )
    if len(seen) != 3:
        raise ValueError("missing locale")


def records(folder, name, files):
    if name == "massive":
        yield from massive(folder / "massive-1.1.tar.gz")
        return
    splits = {}
    for f in files:
        if f.endswith(".csv"):
            with (folder / f).open(encoding="utf-8-sig", newline="") as stream:
                for fields in csv.reader(stream):
                    if not fields or not fields[0].strip():
                        continue
                    identity = fields[0].strip()
                    if identity in splits:
                        raise ValueError("ambiguous membership")
                    splits[identity] = Path(f).stem
    for f in files:
        path = folder / f
        if name == "gsm8k" and f != "gsm8k-license":
            with path.open(encoding="utf8") as stream:
                for j, line in enumerate(stream, 1):
                    d = json.loads(line)
                    group = re.sub(
                        r"[\d,.]+", "#", " ".join(d["question"].lower().split())
                    )
                    if not d["answer"]:
                        raise ValueError("missing solution")
                    yield f.split("-")[1], group, "en", "human-problem", f, j
        elif f.endswith(".json") and not f.endswith(("schema.json", "ontology.json")):
            for j, d in enumerate(json.loads(path.read_bytes())):
                if name == "sgd":
                    part = f.split("/")[0]
                    if not d["turns"] or not d["services"]:
                        raise ValueError("dialogue")
                    yield (
                        part,
                        [part, d["dialogue_id"]],
                        "en",
                        "simulator-plus-crowd",
                        f,
                        j,
                    )
                else:
                    identity = d["conversation_id"]
                    turns = d.get("utterances")
                    self_written = "woz-dialogs" not in f
                    if (
                        not isinstance(turns, list)
                        or (self_written and not turns)
                        or any(
                            not isinstance(turn, dict)
                            or not isinstance(turn.get("text"), str)
                            or not turn["text"].strip()
                            for turn in turns
                        )
                    ):
                        raise ValueError("dialogue")
                    part = (
                        splits.pop(identity, "unassigned")
                        if self_written
                        else "unassigned"
                    )
                    yield (
                        part,
                        identity,
                        "en",
                        "crowd-self" if self_written else "human-woz-transcript",
                        f,
                        j,
                    )
    if splits:
        raise ValueError("orphan split")


def index(db, name, rows):
    db.executescript("""
 create table members(part text, lineage text, locale text, origin text, file text, position integer);
 create index grouped on members(lineage,part);
 create table schemas(part text,variant text,file text,primary key(part,variant));
 """)

    def entries():
        for part, identity, locale, origin, f, j in rows:
            if part not in ("train", "dev", "test", "unassigned") or not identity:
                raise ValueError("membership")
            yield part, key([name, identity]), locale, origin, f, j

    db.executemany("insert into members values(?,?,?,?,?,?)", entries())
    db.execute(
        "create table eligible as select lineage,min(part) part from members group by lineage having count(distinct part)=1"
    )
    db.execute("create unique index groups_idx on eligible(lineage)")
    if (
        name == "massive"
        and db.execute(
            "select 1 from members group by lineage having count(*)!=3 or count(distinct locale)!=3 or count(distinct part)!=1 limit 1"
        ).fetchone()
    ):
        raise ValueError("parallel split mismatch")
    if name == "sgd":
        for f in PINS[name]["files"]:
            if f.endswith("/schema.json"):
                parts = f.split("/")
                db.execute(
                    "insert into schemas values(?,?,?)",
                    (parts[-2], parts[-3] if len(parts) > 2 else "base", f),
                )
        if db.execute("select count(*) from schemas").fetchone()[0] != 18:
            raise ValueError("schema set")


def sample(db, part, n, seed):
    # Return entire groups. Keep handles local to the caller.
    groups = [
        g for (g,) in db.execute("select lineage from eligible where part=?", (part,))
    ]
    return sorted(groups, key=lambda g: key([seed, g]))[:n]


def schema_maps(db, folder):
    """Use the release's ordered correspondence without modifying utterances."""
    db.execute(
        "create table correspondence(part text, variant text, service text, target text, slots text, intents text)"
    )
    for part in ("train", "dev", "test"):
        base = json.loads((folder / part / "schema.json").read_bytes())
        for variant, f in db.execute(
            "select variant,file from schemas where part=? and variant!='base'", (part,)
        ):
            for a, b in zip(base, json.loads((folder / f).read_bytes()), strict=True):

                def names(k):
                    return json.dumps(
                        [
                            [x["name"], y["name"]]
                            for x, y in zip(a[k], b[k], strict=True)
                        ]
                    )

                db.execute(
                    "insert into correspondence values(?,?,?,?,?,?)",
                    (
                        part,
                        variant,
                        a["service_name"],
                        b["service_name"],
                        names("slots"),
                        names("intents"),
                    ),
                )


def pointers(db, part, group):
    # No implicit fallback to a different split or an overlapping source.
    rows = db.execute(
        "select locale,origin,file,position from members join eligible using(lineage,part) where part=? and lineage=?",
        (part, group),
    ).fetchall()
    if not rows:
        raise PermissionError("ineligible group")
    return rows


def build(root, name, args):
    folder = root / name
    folder.mkdir(exist_ok=True)
    files = {}
    for j, entry in enumerate(sources(name), 1):
        f, url, size, check = entry
        files[f] = dict(
            url=url,
            bytes=size,
            upstream=check,
            sha256=acquire(folder, entry, args.offline),
        )
        if j % 25 == 0:
            print(json.dumps(dict(collection=name, verified=j)), flush=True)
    manifest = dict(
        collection=name,
        version=1,
        license=LICENSE[name],
        release={
            "tm1": "Taskmaster-1 2019",
            "tm4": "Taskmaster-4 2024 dialogues",
            "sgd": "SGD plus SGD-X v1-v5",
            "massive": "MASSIVE 1.1",
            "gsm8k": "B1 original JSONL",
        }[name],
        annotation_policy="original bytes retained, evaluator only",
        files=files,
        rights="private storage, indexing and offline evaluation only",
        training=False,
        conditioning=False,
        redistribution=False,
        transfer=False,
        review="external-language.md",
    )
    copy = folder / "manifest.json"
    if copy.exists() and json.loads(copy.read_bytes()) != manifest:
        raise ValueError("registration mismatch")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        path = Path(tmp) / "index.sqlite3"
        db = sqlite3.connect(path)
        try:
            index(db, name, records(folder, name, files))
            if name == "sgd":
                schema_maps(db, folder)
            db.execute("create table registration(metadata text)")
            db.execute("insert into registration values(?)", (json.dumps(manifest),))
            summary = db.execute(
                "select part,origin,locale,count(*),count(distinct lineage) from members group by part,origin,locale"
            ).fetchall()
            if not summary:
                raise ValueError("empty")
            overlap = db.execute(
                "select count(distinct lineage) from members where lineage not in (select lineage from eligible)"
            ).fetchone()[0]
            chosen = (
                sample(db, args.split, args.groups, args.seed) if args.groups else []
            )
            db.commit()
            if db.execute("pragma integrity_check").fetchone()[0] != "ok":
                raise ValueError("integrity")
        finally:
            db.close()
        if args.groups:
            label = f"sample-{args.split}-{args.seed}-{args.groups}.json"
            (Path(tmp) / label).write_text(json.dumps(chosen), encoding="utf8")
            os.replace(Path(tmp) / label, folder / label)
        shutil.copyfile(
            ROOT / "docs/external-language.md", folder / "external-language.md"
        )
        (Path(tmp) / "manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf8"
        )
        os.replace(Path(tmp) / "manifest.json", copy)
        os.replace(path, folder / "index.sqlite3")
    print(
        json.dumps(
            dict(
                collection=name,
                counts=summary,
                overlap_quarantined=overlap,
                selected_groups=len(chosen),
            )
        ),
        flush=True,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("collections", nargs="+", choices=list(LICENSE), type=str.lower)
    p.add_argument("--root", required=True)
    p.add_argument("--groups", type=int, default=0)
    p.add_argument("--seed", type=int, default=5522)
    p.add_argument(
        "--split", choices=["train", "dev", "test", "unassigned"], default="train"
    )
    p.add_argument("--dry", action="store_true")
    p.add_argument("--offline", action="store_true")
    args = p.parse_args()
    if not 0 <= args.groups <= 1000000:
        raise ValueError("groups")
    failed = False
    for name in dict.fromkeys(args.collections):
        if args.dry:
            print(
                json.dumps(
                    dict(collection=name, source_bytes=sum(e[2] for e in sources(name)))
                )
            )
            continue
        try:
            root = library(args.root)
            if any(
                (p / "library.sqlite3").exists() or (p / "campaign.json").exists()
                for p in [root, *root.parents, root / name]
            ):
                raise PermissionError
            build(root, name, args)
        except Exception as error:
            failed = True
            print(
                json.dumps(
                    dict(
                        collection=name,
                        error=type(error).__name__,
                        reason=str(error)
                        if type(error) == ValueError
                        else "check source, local integrity and free space",
                    )
                ),
                file=sys.stderr,
            )
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
