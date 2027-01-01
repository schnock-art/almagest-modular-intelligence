# SPDX-License-Identifier: MPL-2.0
"""Opt-in private diagnostic. No external material enters synthetic trials."""

import gzip
import hashlib
import json
from collections import Counter, defaultdict
from time import perf_counter_ns as now
from urllib.request import urlopen
from xml.etree import ElementTree as ET
from lg4 import require, pack

UD = "https://raw.githubusercontent.com/UniversalDependencies/UD_English-EWT/r2.17/"
URLS = {
    "princeton.html": "https://wordnet.princeton.edu/license-and-commercial-use",
    "community.html": "https://en-word.net/",
    "oewn-license.md": "https://raw.githubusercontent.com/globalwordnet/english-wordnet/2026-edition/LICENSE.md",
    "english-wordnet-2026.xml.gz": "https://en-word.net/static/english-wordnet-2026.xml.gz",
    "README.md": UD + "README.md",
    "LICENSE.txt": UD + "LICENSE.txt",
    "en_ewt-ud-test.conllu": UD + "en_ewt-ud-test.conllu",
}


def fetch(folder):
    for name, url in URLS.items():
        dest = folder / name
        receipt = folder / (name + ".json")
        if not receipt.exists():
            with urlopen(url, timeout=60) as src:
                require(src.geturl().startswith("https://"))
                data = src.read(64 * 2**20)
                require(0 < len(data) < 64 * 2**20)
                if name == "princeton.html":
                    require(
                        b"Copyright 2006" in data
                        and b"MERCHANTABILITY"
                        in b"".join(data.replace(b"-", b"").upper().split())
                        and b"TITLE TO COPYRIGHT" in data.upper()
                    )
                if name.endswith(".gz"):
                    require(data.startswith(b"\x1f\x8b"))
                if name.endswith(".conllu"):
                    require(b"# sent_id" in data)
                if name == "README.md":
                    require(b"2.17" in data and b"ShareAlike" in data)
                if name.endswith(("LICENSE.txt", "license.md")):
                    require(b"4.0" in data)
                if dest.exists():
                    require(dest.read_bytes() == data, "orphan differs")
                else:
                    temp = folder / (name + ".partial")
                    temp.write_bytes(data)
                    temp.replace(dest)
                receipt.write_bytes(pack([url, hashlib.sha256(data).hexdigest()]))
        verify(folder, name)


def verify(folder, name):
    data = (folder / name).read_bytes()
    require(
        json.loads((folder / (name + ".json")).read_bytes())
        == [URLS[name], hashlib.sha256(data).hexdigest()],
        "external drift",
    )


def wordnet(stream):
    start = now()
    forms = defaultdict(set)
    gloss = {}
    relations = Counter()
    parents = defaultdict(set)
    examples = {}
    version = None
    for _, node in ET.iterparse(stream):
        if node.tag == "LexicalEntry":
            word = node.find("Lemma").get("writtenForm").casefold()
            for sense in node.findall("Sense"):
                forms[word].add(sense.attrib["synset"])
                relations.update(
                    x.get("relType") for x in sense.findall("SenseRelation")
                )
            node.clear()
        elif node.tag == "Synset":
            key = node.attrib["id"]
            gloss[key] = node.findtext("Definition", "")
            if node.findtext("Example"):
                examples[key] = node.findtext("Example")
            for edge in node.findall("SynsetRelation"):
                kind = edge.get("relType")
                relations[kind] += 1
                if kind == "hypernym":
                    parents[key].add(edge.attrib["target"])
            node.clear()
        elif node.tag == "Lexicon":
            version = node.get("version")
        require(len(forms) <= 300000 and len(gloss) <= 150000)
    require(version == "2026" and len(gloss) > 0, "edition")
    parse = now() - start
    # Evaluate ancestor entailment using only direct parent adjacency.
    # Independently remove each direct edge and search the remaining parent-only projection.
    eligible = masked = recovered = 0
    for a, ps in parents.items():
        for b in sorted(ps):
            for c in sorted(parents.get(b, ())):
                if c in ps or a == c:
                    continue
                eligible += 1
                # conventional two-hop join versus independent queue walk
                queue = [(a, 0)]
                seen = set()
                while queue:
                    k, d = queue.pop()
                    if k in seen and d == 2:
                        continue
                    seen.add(k)
                    if d < 2:
                        queue.extend((x, d + 1) for x in parents.get(k, ()))
                recovered += c in seen
                masked += int(not (ps - {b}))
                break
        if eligible >= 1000:
            break
    # IDs are opaque join keys. Neither inverse edges nor glosses enter the solver.
    # One query per child. A remaining path proves ancestry only.
    held = paths = 0
    for child in sorted(parents)[:1000]:
        hidden = min(parents[child])
        work = list(parents[child] - {hidden})
        visited = {child}
        while work:
            cur = work.pop()
            if cur in visited:
                continue
            visited.add(cur)
            work.extend(parents.get(cur, ()))
        held += 1
        paths += hidden in visited
    by_gloss = defaultdict(set)
    aliases = Counter()
    for k, v in gloss.items():
        if v:
            by_gloss[" ".join(v.casefold().split())].add(k)
    for senses in forms.values():
        aliases.update(senses)
    # Mask whole connected components of the form-sense incidence graph.
    withheld = set()
    family = set()
    for word in sorted(forms):
        if len(withheld) >= 1000:
            break
        if word in withheld or len(forms[word]) != 1:
            continue
        withheld.add(word)
        family.update(forms[word])
    changed = True
    while changed:
        before = len(family)
        for word, senses in forms.items():
            if family.intersection(senses):
                withheld.add(word)
                family.update(senses)
        changed = len(family) != before
    remaining = {w: s for w, s in forms.items() if w not in withheld}
    require(not any(s & family for s in remaining.values()))
    scales = []
    keys = sorted(gloss)
    for n in (1000, 10000, 50000, 100000):
        if n > len(keys):
            continue
        start = now()
        index = {k: gloss[k] for k in keys[:n]}
        cost = now() - start
        start = now()
        hits = sum(bool(index[k]) for k in keys[:1000])
        scales.append([n, cost, now() - start, hits])

    def token(text):
        return set(text.casefold().split())

    contexts = correct = ties = 0
    for word, senses in forms.items():
        if len(senses) < 2:
            continue
        for k in senses:
            if k not in examples or word not in token(examples[k]):
                continue
            words = token(examples[k]) - {word}
            scores = {x: len(words & token(gloss[x])) for x in senses}
            best = [x for x in senses if scores[x] == max(scores.values())]
            contexts += 1
            ties += len(best) > 1
            correct += best == [k]
    return dict(
        forms=len(forms),
        concepts=len(gloss),
        polysemy=sum(len(x) > 1 for x in forms.values()),
        relations=relations,
        parse_ns=parse,
        scales=scales,
        closure=[eligible, recovered, masked],
        context=[contexts, correct, ties],
        synonym_sets=sum(v > 1 for v in aliases.values()),
        masked_forms=[
            len(withheld),
            len(family),
            sum(w in remaining for w in withheld),
        ],
        masked_parents=[held, paths, held - paths],
        exact_gloss_unique=sum(len(s) == 1 for s in by_gloss.values()),
        parent_density=sum(map(len, parents.values()))
        / max(1, len(gloss) * (len(gloss) - 1)),
    )


def ewt(lines):
    arcs = Counter()
    sentences = 0
    exact = 0
    for line in lines:
        if line.startswith("# sent_id"):
            sentences += 1
        fields = line.rstrip().split("\t")
        if fields[0].isdigit():
            require(len(fields) == 10)
            arcs[fields[7]] += 1
            exact += int(fields[6]) == int(fields[0]) - 1
    require(sentences and arcs)
    return dict(sentences=sentences, dependencies=arcs, previous_token_head_hits=exact)


def external(base, mode):
    folder = base / "public"
    folder.mkdir(exist_ok=True)
    if mode == "Fetch":
        return fetch(folder)
    for name in URLS:
        verify(folder, name)
    with gzip.open(folder / "english-wordnet-2026.xml.gz") as stream:
        wn = wordnet(stream)
    require(wn["concepts"] == 107535, "unexpected population")
    with (folder / "en_ewt-ud-test.conllu").open(encoding="utf8") as stream:
        ud = ewt(stream)
    result = dict(wordnet=wn, ewt=ud)
    dest = folder / ("diagnostic-" + str(now()) + ".json")
    dest.write_bytes(pack(result))
    print(dest)
