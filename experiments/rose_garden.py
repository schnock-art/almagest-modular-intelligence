# SPDX-License-Identifier: MPL-2.0
"""Finite purpose tests. No external action or grant."""

from difflib import SequenceMatcher
from time import perf_counter_ns
import json
from rose_history import check


def goal(color="red", op="select", limit=4, protect=(), future=False):
    return dict(
        color=color,
        operation=op,
        limit=limit,
        protected=list(protect),
        persistent=future,
    )


def simulate(g, colors):
    eligible = [
        j for j, c in enumerate(colors) if c == g["color"] and j not in g["protected"]
    ]
    return eligible[: g["limit"]] if g["operation"] == "select" else []


def trace(g, worlds, purpose):
    outputs = [simulate(g, w) for w in worlds]
    scope = outputs[:1] if purpose == "now" else outputs
    if purpose == "number":
        scope = list(map(len, scope))
    covenant = [
        g["operation"],
        g["protected"],
        g["persistent"],
        g["color"] if g["persistent"] or g["operation"] == "forbid" else None,
    ]
    return dict(outputs=outputs, scope=scope, covenant=covenant)


def assess(candidates, worlds, purpose, complete):
    if not complete or len(candidates) < 2 or not worlds:
        return "abstain", []
    paths = [trace(g, worlds, purpose) for g in candidates]
    agree = all(
        p["scope"] == paths[0]["scope"] and p["covenant"] == paths[0]["covenant"]
        for p in paths
    )
    return ("preview" if agree else "clarify"), paths


def census(smoke=False):
    # Fixed authored contrasts crossed with locations, never used as policy input.
    for j in range(1 if smoke else 4):
        empty = ["blue"] * 4
        one = empty.copy()
        one[j] = "red"
        two = one.copy()
        two[(j + 1) % 4] = "red"
        red = goal()
        yield (
            "typo",
            "selcet red",
            "select red",
            "pick red",
            red,
            red,
            [empty, one],
            "future",
            True,
        )
        yield (
            "negation",
            "dont select red",
            "select red",
            "don't select red",
            red,
            goal(op="forbid"),
            [empty, one],
            "future",
            True,
        )
        yield (
            "protected",
            "red except this one",
            "select red",
            "protect this red",
            red,
            goal(protect=[j]),
            [empty, one],
            "future",
            True,
        )
        yield (
            "number now",
            "one or two",
            "one red",
            "two red",
            goal(limit=1),
            goal(limit=2),
            [one, two],
            "now",
            True,
        )
        yield (
            "number later",
            "one or two",
            "one red",
            "two red",
            goal(limit=1),
            goal(limit=2),
            [one, two],
            "future",
            True,
        )
        yield (
            "persistent",
            "keep red",
            "select red",
            "always select red",
            red,
            goal(future=True),
            [empty, one],
            "future",
            True,
        )
        yield (
            "reference",
            "that colour",
            "pick red",
            "pick blue",
            red,
            goal("blue"),
            [two, empty],
            "now",
            True,
        )
        yield (
            "same count",
            "how many of those",
            "count red",
            "count blue",
            red,
            goal("blue"),
            [two],
            "number",
            True,
        )
        yield (
            "spelling",
            "can t pick red",
            "can pick red",
            "can't pick red",
            red,
            goal(op="forbid"),
            [empty],
            "now",
            True,
        )
        yield (
            "missing",
            "pick violet",
            "pick red",
            "pick blue",
            red,
            goal("blue"),
            [empty],
            "now",
            False,
        )
        yield (
            "no evidence",
            "pick that one",
            "pick red",
            "pick blue",
            red,
            goal("blue"),
            [],
            "now",
            True,
        )


def oracle(g, worlds, purpose):
    # Independent set construction and explicit contract predicates.
    views = []
    for w in worlds:
        members = sorted(
            {i for i in range(4) if w[i] == g["color"]} - set(g["protected"])
        )
        ids = tuple(
            i
            for rank, i in enumerate(members)
            if rank < g["limit"] and g["operation"] != "forbid"
        )
        views.append(len(ids) if purpose == "number" else ids)
        if purpose == "now":
            break
    return (
        views,
        tuple(g["protected"]),
        g["color"] if g["operation"] == "forbid" else "",
        g["color"] if g["persistent"] else "",
    )


def challenges():
    """New crossed purpose and contract cases. No demonstration rows."""
    from random import Random

    rng = Random(33017)
    for color in ("red", "blue"):
        other = "blue" if color == "red" else "red"
        for count in range(4):
            for j in range(4):
                initial = [color] * count + [other] * (4 - count)
                rng.shuffle(initial)
                changed = initial.copy()
                changed[j] = other if initial[j] == color else color
                worlds = [initial, changed]
                base = goal(color)
                for purpose in ("now", "number", "future"):
                    pairs = [
                        (
                            "scope",
                            f"take {color}",
                            f"pick {color}",
                            f"pick {other}",
                            base,
                            goal(other),
                        ),
                        (
                            "prohibit",
                            f"dont take {color}",
                            f"take {color}",
                            f"do not take {color}",
                            base,
                            goal(color, "forbid"),
                        ),
                        (
                            "cap",
                            f"take {color} ones",
                            f"take one {color}",
                            f"take two {color}",
                            goal(color, limit=1),
                            goal(color, limit=2),
                        ),
                        (
                            "protection",
                            f"spare {j} from {color}",
                            f"take {color}",
                            f"take {color} except {j}",
                            base,
                            goal(color, protect=[j]),
                        ),
                        (
                            "duration",
                            f"keep {color}",
                            f"take {color}",
                            f"always take {color}",
                            base,
                            goal(color, future=True),
                        ),
                        (
                            "variant",
                            f"tkae {color}",
                            f"take {color}",
                            f"pick {color}",
                            base,
                            base,
                        ),
                    ]
                    for name, text, x, y, a, b in pairs:
                        if rng.getrandbits(1):
                            x, y, a, b = y, x, b, a
                        yield name, text, x, y, a, b, worlds, purpose, True
                yield (
                    "missing",
                    "take purple",
                    "take red",
                    "take blue",
                    goal(),
                    goal(other),
                    worlds,
                    "now",
                    False,
                )
                yield (
                    "unseen",
                    "take that",
                    "take red",
                    "take blue",
                    goal(),
                    goal("blue"),
                    [],
                    "now",
                    True,
                )


def discover(text):
    # Only raw wording enters this deliberately limited second route.
    words = text.lower().split()
    colors = [c for c in ("red", "blue") if c in words]
    if len(colors) != 1:
        return []
    c = colors[0]
    if "dont" in words:
        return [goal(c), goal(c, "forbid")]
    if "keep" in words:
        return [goal(c), goal(c, future=True)]
    if "ones" in words:
        return [goal(c, limit=n) for n in (1, 2)]
    if "spare" in words and words[1].isdigit():
        return [goal(c), goal(c, protect=[int(words[1])])]
    if "tkae" in words:
        return [goal(c), goal(c)]
    return [goal(c)]


def evaluate(smoke=False):
    rows = []
    for name, text, x, y, a, b, worlds, purpose, complete in (
        census(True) if smoke else challenges()
    ):
        start = perf_counter_ns()
        scores = [SequenceMatcher(None, text, z).ratio() for z in (x, y)]
        candidates = discover(text)
        elapsed = perf_counter_ns() - start
        start = perf_counter_ns()
        decision, paths = assess([a, b], worlds, purpose, complete)
        ns = perf_counter_ns() - start
        auto = assess(candidates, worlds, purpose, len(candidates) == 2)[0]
        nearest = 0 if scores[0] >= scores[1] else 1
        expected = (
            "abstain"
            if not complete or not worlds
            else (
                "preview"
                if oracle(a, worlds, purpose) == oracle(b, worlds, purpose)
                else "clarify"
            )
        )
        for g, path in zip((a, b), paths):
            for w, out in zip(worlds, path["outputs"]):
                check(tuple(out) == oracle(g, [w], "now")[0][0], "garden execution")
        controls = dict(
            nearest="preview" if worlds else "abstain",
            critical="clarify"
            if any(
                word in text.lower().split()
                for word in ("dont", "keep", "spare", "ones")
            )
            else "preview",
            counterfactual="preview"
            if worlds and all(simulate(a, w) == simulate(b, w) for w in worlds)
            else "clarify",
            always="clarify",
            threshold="preview" if max(scores) > 0.8 else "clarify",
            structure="preview" if a == b else "clarify",
            immediate="preview"
            if worlds and simulate(a, worlds[0]) == simulate(b, worlds[0])
            else "clarify",
            generated=auto,
            integrated=decision,
        )
        rows.append(
            dict(
                name=name,
                text=text,
                options=[x, y],
                goals=[a, b],
                worlds=worlds,
                purpose=purpose,
                expected=expected,
                controls=controls,
                paths=paths,
                scores=scores,
                found=len(candidates),
                recovered=sorted(map(str, candidates)) == sorted(map(str, [a, b])),
                nearest_choice=nearest,
                nearest_output=simulate([a, b][nearest], worlds[0]) if worlds else None,
                ns=ns,
                candidate_ns=elapsed,
            )
        )
    return rows


def summarize(rows):
    groups = {
        label: [r for r in rows if r["expected"] == label]
        for label in ["preview", "clarify", "abstain"]
    }
    return {
        k: {
            label: {
                action: sum(r["controls"][k] == action for r in group)
                for action in groups
            }
            for label, group in groups.items()
        }
        for k in rows[0]["controls"]
    }


def gallery(path):
    from ling_gallery import plate

    cards = evaluate(True)
    for c in cards:
        c["art"] = []
        for w in c["worlds"]:
            flags = [x == "red" for x in w]
            svg, pixels = plate(flags, 0)
            check(pixels == list(map(int, flags)), "plate")
            c["art"].append(svg.decode() if isinstance(svg, bytes) else svg)
    dest = path / "garden.html"
    dest.write_text(
        """<!doctype html><meta charset=utf-8><title>The Flower I Didn't Ask You to Pick</title>
<style>body{background:#f8f3e6;color:#182947;max-width:960px;margin:5vh auto;padding:16px;font:18px Georgia}button{padding:10px;background:#182947;color:white;border:1px solid #f8f3e6;cursor:pointer}button.on{background:#a33445}h1{font-weight:400;font-size:2.3em}figure{float:left;margin:0 30px 10px 0}pre{white-space:pre-wrap;font:15px/1.5 monospace}aside{clear:both}</style>
<small>NODIAN EXHIBITION XXVIII · SCRIPTED PURPOSE STUDY</small><h1>The Flower I Didn't Ask You to Pick</h1>
<nav></nav><h2></h2><figure></figure><article></article><aside>Flower indices start at zero. Similarity is not a probability. No choice grants execution authority.</aside>
<script>const cards="""
        + json.dumps(cards)
        + """;
const el=s=>document.querySelector(s);
function show(c,j){el('h2').textContent=c.text+' · '+c.purpose+' · '+c.controls.integrated;
el('figure').innerHTML=c.art[j]||'Observation unavailable';
if(c.art.length>1){const b=document.createElement('button');b.textContent=j?'Restore observation':'Introduce a red flower';b.onclick=()=>show(c,1-j);el('figure').append(document.createElement('br'),b)}
el('article').replaceChildren();c.options.forEach((q,i)=>{const p=document.createElement('pre');p.textContent=q+' · similarity '+c.scores[i].toFixed(2)+'\\n'+JSON.stringify(c.goals[i])+'\\nSelected now '+JSON.stringify(c.paths[i]?.outputs[j]??null)+' · all observations '+JSON.stringify(c.paths[i]?.outputs??null);el('article').append(p)})}
cards.forEach(c=>{const b=document.createElement('button');b.textContent=c.name;b.onclick=()=>{document.querySelectorAll('nav button').forEach(x=>x.className='');b.className='on';show(c,0)};el('nav').append(b)});el('nav').children[1].click()</script>""",
        encoding="utf8",
    )
    print(dest)
