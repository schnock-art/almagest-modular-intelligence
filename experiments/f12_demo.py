"""Supplied meanings and bounded examples. No linguistic inference."""

from dataclasses import asdict
from statistics import median
from f12_core import Grade, Concept, Reading, modify, aggregate, edit, ART
from f12_gallery import gallery, continuum, select

CATALOGUE = {
    "near": ("distance", "pixel", "canvas", 20, False),
    "far": ("distance", "pixel", "canvas", 20, True),
    "small": ("diameter", "pixel", "neighbours", 40, False),
    "large": ("diameter", "pixel", "neighbours", 40, True),
    "dense": ("edges / possible", "ratio", "graph", 1, True),
    "sparse": ("edges / possible", "ratio", "graph", 1, False),
    "approximately equal": ("absolute difference", "kelvin", "instrument", 2, False),
    "roughly symmetrical": (
        "half-turn mask disagreement",
        "fraction",
        "image",
        0.25,
        False,
    ),
    "warm": ("warm pixel fraction", "fraction", "image", 1, True),
    "irregular": ("radial dispersion", "ratio", "flower", 0.5, True),
    "contained": ("contained fraction", "fraction", "canvas", 1, True),
    "approximately centred": ("centroid deviation", "pixel", "canvas", 50, False),
    "similar": ("normalised distance", "ratio", "codes", 1, False),
    "dissimilar": ("normalised distance", "ratio", "codes", 1, True),
    "compatible": ("validation error", "fraction", "task", 0.3, False),
    "expensive": ("wall time", "ms", "alternatives", 10, True),
}


def evaluate():
    r = Reading(10, 1, "pixel", "canvas", "demonstration")

    def run(scale, curve):
        out = Concept("near", "distance", r.unit, r.frame, scale, curve).evaluate(r)
        return None if out is None else [g.value for g in out]

    return {
        curve: [run(s, curve) for s in (12, 20, 80, None)]
        for curve in ("linear", "gaussian")
    }


def comparison():
    return dict(
        operators={
            op: select(2400503, ART, op)[1]["index"]
            for op in ("min", "product", "weighted")
        },
        modifiers={
            word: modify(Grade(0.8), word).value
            for word in "very extremely somewhat slightly almost mostly approximately more less".split()
        },
        duplicates={
            op: [aggregate([Grade(0.8)] * n, op).value for n in (1, 2, 4, 8, 16)]
            for op in ("min", "product", "mean", "luk", "sum")
        },
        median_reference=[
            median(a) for a in ([8, 10, 12], [40, 50, 60], [8, 10, 1000])
        ],
    )


def demo(command, op):
    if command == "concept":
        if op == "inspect":
            return [
                asdict(Concept(k, *v[:4], increasing=v[4]))
                for k, v in CATALOGUE.items()
            ]
        if op == "evaluate":
            return evaluate()
        if op == "compare":
            return comparison()
    else:
        if op == "gallery":
            return gallery()
        if op == "continuum":
            return continuum(2400300, True)
        if op == "compare":
            return [select(s, ART, "product")[1] for s in range(2400400, 2400404)]
        if op in ("generate", "replay", "edit"):
            a = edit(2400000, True, False)
            b = edit(2400000, True, op == "edit")
            return dict(
                seed=2400000,
                version="ami.stream.v1/f12.v1",
                before=a,
                after=b,
                unchanged=[k for k in a if a[k] == b[k]],
            )
    raise SystemExit("unsupported demonstration")
