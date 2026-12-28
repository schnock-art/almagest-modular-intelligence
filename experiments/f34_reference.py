"""Independent referee. Sees delivered RGB and a private reference only."""

from math import hypot
from itertools import combinations
import numpy as np
import cv2 as cv


def judge(goal, image):
    if image.shape != (256, 256, 3):
        return False
    found = []
    for warm, ink in ((True, (211, 39, 72)), (False, (36, 75, 192))):
        matches = cv.inRange(image, ink, ink)
        n, _, stats, centroids = cv.connectedComponentsWithStats(matches)
        for j in range(1, n):
            if stats[j, -1] < 35:
                continue
            x, y = centroids[j] + 0.5
            if min(x, y) < 15.8 or max(x, y) > 240.2:
                return False
            # Sample white support in an annulus, distinguishing solid silhouettes from separated petals.
            well = image[int(y) - 15 : int(y) + 16, int(x) - 15 : int(x) + 16]
            yy, xx = np.indices(well.shape[:2])
            rr = (xx - 15 + int(x) + 0.5 - x) ** 2 + (yy - 15 + int(y) + 0.5 - y) ** 2
            white = well.min(axis=2) > 220
            outer = white & (rr >= 12**2)
            kind = (
                "suns"
                if outer.sum() > 170
                else "flowers"
                if outer.sum() > 35
                else "tiles"
                if (white & (rr > 9.3**2)).sum() > 22
                else "nodes"
            )
            if kind != goal.kind:
                return False
            found.append((x, y, warm))
    if len(found) != goal.count:
        return False
    if any(
        hypot(x - u, y - v) < 31.7 for (x, y, _), (u, v, _) in combinations(found, 2)
    ):
        return False
    count = sum(p[2] for p in found)
    n = len(found)
    if goal.tone == "warm" and count < n or goal.tone == "cool" and count:
        return False
    if (
        goal.tone == "mostly warm"
        and count * 3 < n * 2
        or goal.tone == "mostly cool"
        and count * 3 > n
    ):
        return False
    row = np.ptp([y for x, y, _ in found]) < 10
    if row != (goal.layout == "row"):
        return False
    if goal.kind == "nodes":
        # Require a single connected foreground including every core.
        _, labels = cv.connectedComponents((image.max(axis=2) > 120).astype(np.uint8))
        if len({labels[int(y), int(x)] for x, y, _ in found}) != 1:
            return False
    extent = max(hypot(x - 128, y - 128) for x, y, _ in found)
    if goal.span == "any":
        return True
    target = {"near": (50, 86), "wide": (86, 108)}[goal.span][int(row)]
    return bool(abs(extent - target) <= 10)
