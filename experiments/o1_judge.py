"""Post-hoc scorer. No construction, detector or policy calls."""

from math import atan2, hypot, pi
from xml.etree import ElementTree as ET

import numpy as np


def score(g, blob, rgb):
    kind, n, r = g
    tree = ET.fromstring(blob)
    if len(tree) != n + 1 or tree.attrib != {"width": "256", "height": "256"}:
        return False
    if any(e.get("id") != f"m{i}" for i, e in enumerate(tree)):
        return False
    frame = tree[0]
    if not frame.tag.endswith("}rect") or [
        frame.get(k) for k in "x y width height stroke stroke-width".split()
    ] != ["18", "18", "220", "220", "#244bc0", "4"]:
        return False
    if not np.all(rgb[18, 20:235] == [36, 75, 192]):
        return False
    pts = []
    for e in list(tree)[1:]:
        if (
            not e.tag.endswith("}circle")
            or e.get("fill") != "#d32748"
            or float(e.get("r")) != r
        ):
            return False
        x, y = float(e.get("cx")), float(e.get("cy"))
        if min(x, y, 256 - x, 256 - y) < 22 + r or any(
            hypot(x - a, y - b) < 2 * r + 3 for a, b in pts
        ):
            return False
        pts.append((x, y))
    xs, ys = zip(*pts)

    def uniform(v):
        v = sorted(set(round(x, 3) for x in v))
        return all(abs(b - a - (v[1] - v[0])) < 0.01 for a, b in zip(v, v[1:]))

    if kind == "column" and (len(set(xs)) != 1 or not uniform(ys)):
        return False
    if kind == "row" and (len(set(ys)) != 1 or not uniform(xs)):
        return False
    if kind == "grid" and (
        not uniform(xs) or not uniform(ys) or min(len(set(xs)), len(set(ys))) < 2
    ):
        return False
    if kind == "orbit":
        radii = [hypot(x - 128, y - 128) for x, y in pts]
        angles = sorted(atan2(y - 128, x - 128) for x, y in pts)
        if max(radii) - min(radii) > 0.01 or any(
            abs(b - a - 2 * pi / n) > 0.001 for a, b in zip(angles, angles[1:])
        ):
            return False
    # Independent analytic disc support. Exclude a one pixel antialias band.
    yy, xx = np.ogrid[:256, :256]
    red = np.all(rgb == [211, 39, 72], axis=2)
    allowed = np.zeros_like(red)
    for x, y in pts:
        d = (xx + 0.5 - x) ** 2 + (yy + 0.5 - y) ** 2
        if not red[d < (r - 1) ** 2].all():
            return False
        allowed |= d <= (r + 1) ** 2
    return not (red & ~allowed).any()
