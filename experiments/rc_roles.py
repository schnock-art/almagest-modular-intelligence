# SPDX-License-Identifier: MPL-2.0
"""Finite roles in a passive two-colour design conversation."""

import re
from enum import StrEnum
from lc_replies import read_reply


class Role(StrEnum):
    TARGET = "target"
    EXCLUDED = "excluded"
    PROTECTED = "protected"
    HISTORY = "historical"
    REPLACED = "superseded"
    CONDITIONAL = "condition"
    QUOTE = "quoted"
    QUERY = "questioned"
    ALTERNATIVE = "alternative"
    REFERENCE = "reference"


COLOURS = {
    "red": "red",
    "blue": "blue",
    "scarlet": "red",
    "crimson": "red",
    "ruby": "red",
    "vermilion": "red",
    "azure": "blue",
    "cobalt": "blue",
    "navy": "blue",
    "sapphire": "blue",
}
OTHER = {"red": "blue", "blue": "red"}


def has(pattern, text):
    return bool(re.search(r"\b(?:" + pattern + r")\b", text))


def mentions(text, expanded):
    words = COLOURS if expanded else OTHER
    return [
        dict(value=COLOURS[m[0]], span=list(m.span()), token=m[0])
        for m in re.finditer("[a-z]+", text)
        if m[0] in words
    ]


NEG = "not|never|except|excluding|exclude|avoid|skip|omit|without|anything but|all but|no more|instead of|rather than|other than|don't|do not|reject|rule out|not the"
LOCK = "spare|protect|leave|preserve|keep off|save|sparing|leaving|unchanged|untouched|off limits|hands off|don't touch|stay away from"
PAST = "previously|formerly|earlier|before|originally|first said|used to|yesterday|last time|initially|thought|had said|apologize for|sorry for"
NOW = "actually|instead|correction|make that|make it|i mean|i meant|now|changed my mind|on second thought|go with|switch to|choose|pick|select|use|settled on|final|want|paint|prefer|but|sorry|no"
DOUBT = "uncertain|maybe|perhaps|neither|both|either|pass|refuse|undecided|not sure|don't know|decline|unsure|can't decide|no preference|not answering|skip this|depends|rather not|don't care|who knows|not telling|no idea"
GAP = "unless|until|while|after|before sunrise|tomorrow|only if|except when|provided|if|whenever|export|send|post|erase|delete|share|private|without revealing|hide|publish|scent|smell|nostalgic|fragrant|accessible|waterproof|glow|glowing|music|sound|animate|print|rotate|texture|velvet|transparent|striped|gradient|glitter|metallic|gold|green|purple|yellow|pink|orange|background|border|edges|stem|leaves|shadow|spots|dots|outline|pattern|largest|smallest|leftmost|rightmost|next to|behind|between|seconds|minutes|inches|pixels|litres|cm|mm|three|four|six|seven|half|alternating|alternate|every other"


def roles(text, ms):
    end = 0
    for j, m in enumerate(ms):
        start, stop = m["span"]
        pre = text[end:start]
        post = text[stop : ms[j + 1]["span"][0] if j + 1 < len(ms) else len(text)]
        end = stop
        part = re.split(r"[.!?;,]|\band\b", pre)[-1]
        suffix = re.split(r"[.!?;,]|\band\b", post)[0]
        role = Role.TARGET
        if text[:start].count(chr(34)) % 2:
            role = Role.QUOTE
        elif has("if|suppose|imagine|would have", part):
            role = Role.CONDITIONAL
        elif has("she said|he said|they said|quoted|she suggested", part):
            role = Role.QUOTE
        elif has("did you|can you tell|was it|is it", part):
            role = Role.QUERY
        elif has("next to|beside|near|than the", part) and not has(NEG, part):
            role = Role.REFERENCE
        elif has(NEG, part) or has(
            "is out|is excluded|is off the table|is a no", suffix
        ):
            role = Role.EXCLUDED
        elif has(LOCK, part) or has(
            "alone|untouched|unchanged|protected|off limits|as (it|they) (is|are)|out of it",
            suffix,
        ):
            role = Role.PROTECTED
        elif has(PAST, pre) and not has("now|actually|i mean|i meant", part):
            role = Role.HISTORY
        elif has("or", part):
            role = Role.ALTERNATIVE
        if role == Role.TARGET and has(NOW, pre) and not has("instead of", pre):
            for earlier in ms[:j]:
                if earlier["role"] == Role.TARGET:
                    earlier["role"] = Role.REPLACED
        m.update(role=role, scope=[start - len(part), stop + len(suffix)])
    return ms


def unresolved(t, ms, mode):
    reasons = []
    if has(DOUBT, t) or "?" in t or has("or", t):
        reasons.append("uncertain or queried")
    if has(GAP, t) or re.search(r"\d+\s*[a-z]+", t):
        reasons.append("unsupported requirement")
    if any(
        m["role"]
        in (Role.QUOTE, Role.CONDITIONAL, Role.QUERY, Role.ALTERNATIVE, Role.REFERENCE)
        for m in ms
    ):
        reasons.append("nonoperative scope")
    if has("and|also|plus|with", t) and not has(
        "five|ring|select|leave|protect|keep|spare|thanks|please|rest|other|unchanged|alone",
        t,
    ):
        reasons.append("unchecked composition")
    if (
        mode == "reply"
        and has(
            "is red|is blue|were red|were blue|was red|was blue|look red|look blue", t
        )
        and not has(NOW, t)
    ):
        reasons.append("possible report")
    return reasons


def parse(text, mode="reply", expanded=True, guard=True, complete=True):
    if (
        mode not in ("reply", "standalone")
        or not isinstance(text, str)
        or len(text) > 4096
    ):
        raise ValueError("bounded text and mode required")
    t = text.lower().replace(chr(8217), "'")
    ms = roles(t, mentions(t, expanded))
    excluded = {m["value"] for m in ms if m["role"] in (Role.EXCLUDED, Role.PROTECTED)}
    positive = {m["value"] for m in ms if m["role"] == Role.TARGET}
    count = has("five|5|quintet", t)
    ring = has("circle|circular|ring|round|wreath", t)
    op = "answer" if mode == "reply" else "edit" if count or ring else "select"
    reasons = []
    candidates = positive or (set(OTHER) - excluded if excluded and complete else set())
    if excluded and not complete:
        reasons.append("incomplete domain")
    if len(candidates) != 1 or positive & excluded:
        reasons.append("missing or conflicting target")
    if mode == "standalone" and not complete:
        reasons.append("incomplete population")
    residual = unresolved(t, ms, mode) if guard else []
    if guard and op == "edit" and not (count and ring):
        residual.append("unbound preservation")
    if guard and has(
        "don't select|do not select|never select|don't make all|no more than|all but two|not all",
        t,
    ):
        residual.append("prohibition or quantifier requires distinct scope")
    if guard and op == "select" and not excluded:
        residual.append("missing protection")
    if (
        guard
        and excluded
        and not positive
        and mode == "standalone"
        and not has(
            "rest|others|other|everything|all|every|select|choose|pick|change", t
        )
    ):
        residual.append("protection alone")
    target = next(iter(candidates)) if not reasons and not residual else None
    return dict(
        source=text,
        mode=mode,
        mentions=ms,
        operation=op,
        target=target,
        candidates=sorted(candidates),
        protected=sorted(excluded),
        preserve=dict(count=5 if count else None, layout="ring" if ring else None),
        unresolved=reasons + residual,
        residual=[text] if residual else [],
        permissions=[],
    )


def baseline(t, method):
    if method == "frozen":
        return read_reply(t)
    text = t.lower()
    ms = mentions(text, method == "vocab")
    if not ms:
        return None
    if method == "first":
        return ms[0]["value"]
    if method == "neg" and has(NEG, text[: ms[-1]["span"][0]]):
        return OTHER[ms[-1]["value"]]
    if method == "lexical" and len({m["value"] for m in ms}) > 1:
        return None
    return ms[-1]["value"]
