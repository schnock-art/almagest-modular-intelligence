# SPDX-License-Identifier: MPL-2.0
"""Consent-gated offline contribution format. Never sends or publishes a response."""

from collections import Counter
from ling_bind import guarded
from ling_cards import scene
from l_interface import strict
from m314_store import BASE
import re, json

CARDS = {
    "A": ["count", "flowers", "red", 0, ""],
    "B": ["lower", "flowers", "red", 3, ""],
    "C": ["artwork", "flowers", "blue", 5, ""],
    "D": ["unit", "measurement", "", 2, "m:cm"],
}


def blind(args):
    if not args:
        return dict(
            cards=CARDS,
            scene=scene(),
            usage="blind collect B ID then blind score",
            scope="consented local evaluation only",
        )
    path = BASE / "ling" / "human"
    if args[0] == "collect":
        _, card, alias = args
        if card not in CARDS or not re.fullmatch("[a-z0-9]{6,20}", alias):
            raise ValueError("card or random alias")
        print(
            "Original anonymous wording only. No identifying details. Type YES to permit local evaluation and storage. No training, teaching or publication."
        )
        if input() != "YES":
            return dict(stored=False)
        print(
            "Intended slots (operation, collection, colour, number, parameter)",
            CARDS[card],
        )
        text = input()
        if not 0 < len(text) <= 384:
            raise ValueError("length")
        path.mkdir(parents=True, exist_ok=True)
        with (path / (alias + "-" + card + ".json")).open("x", encoding="utf8") as f:
            json.dump(dict(consent="local-v1", card=card, alias=alias, text=text), f)
        return dict(stored=True)
    if args != ["score"]:
        raise ValueError("collect or score")
    tally = Counter()
    authors = set()
    for p in sorted(path.glob("*.json")):
        if p.is_symlink() or p.stat().st_size > 4096:
            raise ValueError("submission")
        x = strict(p.read_text(encoding="utf8"))
        if x.get("consent") != "local-v1" or x["card"] not in CARDS:
            raise ValueError("unreviewed")
        r = guarded(x["text"], scene())
        tally["requests"] += 1
        authors.add(x["alias"])
        tally["accepted"] += r["decision"] == "answer"
        tally["intended_card_match"] += (
            r["decision"] == "answer" and list(r["spec"]) == CARDS[x["card"]]
        )
    return dict(
        summary=tally,
        aliases=len(authors),
        status="requires independent annotation" if authors else "unavailable",
    )
