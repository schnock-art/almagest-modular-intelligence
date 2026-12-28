"""Evaluator only. Hidden disturbance drawn once per brief, never per choice."""

from xml.etree import ElementTree as ET
import math, random
from i_consumer import expected, view, cv2, np


def observe(g, b):
    tree = ET.fromstring(b)
    pts = expected(g)
    cores = [e for e in tree if e.tag.endswith("}circle")]
    xy = [(float(e.get("cx")), float(e.get("cy"))) for e in cores]
    position = len(pts) == len(xy) and all(
        min(math.dist(a, p) for a in xy) < 0.01 for p in pts
    )
    size = all(float(e.get("r")) >= g["min_radius"] for e in cores)
    curves = [e for e in tree if e.tag.endswith("}polyline")]
    structure = (
        len(curves) == (0 if g["design"] == "plain" else 3)
        and all(len(e.get("points").split()) == 128 for e in curves)
        and len(tree) == 1 + 2 * len(pts) + len(curves) + (g["kind"] == "wheel")
    )
    img = view(b, "native")
    condition = g["condition"]
    if condition in ("small", "shift"):
        n = 128 if condition == "small" else 96
        img = cv2.resize(
            cv2.resize(img, (n, n), interpolation=cv2.INTER_AREA), (256, 256)
        )
    disturbance = "none"
    if condition == "shift":
        v = random.Random(g["seed"] + 931331).random()
        if v < 0.15:
            img = np.roll(img, 9, axis=1)
            disturbance = "translation"
        elif v < 0.30:
            img[:, :, 0] = np.minimum(img[:, :, 0], 190)
            disturbance = "colour"
    mask = np.zeros((256, 256), np.uint8)
    for rgb in [(239, 169, 41), (211, 39, 72)]:
        mask |= cv2.inRange(
            np.ascontiguousarray(img),
            tuple(x - 6 for x in rgb),
            tuple(x + 6 for x in rgb),
        )
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    visible = (
        len(contours) == len(pts)
        and all(mask[int(y), int(x)] for x, y in pts)
        and all(
            cv2.contourArea(c) >= math.pi * (g["min_radius"] - 1.25) ** 2
            for c in contours
        )
    )
    checks = list(map(bool, (position, size, structure, visible)))
    return dict(
        valid=all(checks),
        checks=checks,
        count=len(contours),
        area=cv2.countNonZero(mask),
        disturbance=disturbance,
    )
