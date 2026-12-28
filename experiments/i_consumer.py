"""Separate vector and pixel checks. Only sealed internal SVGs cross this boundary."""

import itertools
import math
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import sys
from m314_store import ROOT

sys.path.insert(0, str(ROOT / "target/o1-lib"))
import resvg_py


def expected(g):
    n = g["n"]
    if g["kind"] == "wheel":
        return [
            (128 + 84 * math.cos(t), 128 + 84 * math.sin(t))
            for t in np.linspace(0, 2 * math.pi, n, endpoint=False)
        ]
    if g["kind"] == "tiles":
        return list(itertools.product(np.arange(n) * 256 / n + 128 / n, repeat=2))
    if g["kind"] == "mirror":
        return [
            (x, 28 + 100 * (2 * i + 1) / n)
            for i in range(n)
            for x in ((81, 175) if i % 2 else (96, 160))
        ]
    vertices = np.array([[128, 12], [8, 228], [248, 228]])
    return [
        sum(
            (vertices[j] / 2 ** (i + 1) for i, j in enumerate(path)),
            vertices.mean(axis=0) / 2**n,
        )
        for path in itertools.product(range(3), repeat=n)
    ]


def view(b, condition):
    png = resvg_py.svg_to_bytes(svg_string=b.decode(), background="white")
    rgb = cv2.imdecode(np.frombuffer(png, np.uint8), 1)[:, :, ::-1]
    if condition == "thumbnail":
        rgb = cv2.resize(
            cv2.resize(rgb, (32, 32), interpolation=cv2.INTER_AREA), (256, 256)
        )
    if condition == "crop":
        rgb[:, :60] = 0
    if condition == "mono":
        rgb = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)[:, :, None].repeat(3, 2)
    return rgb


def judge(g, b, condition="native"):
    root = ET.fromstring(b)
    rgb = view(b, condition)
    pts = expected(g)
    circles = [e for e in root if e.tag.endswith("}circle")]
    coords = [(float(e.get("cx")), float(e.get("cy"))) for e in circles]
    position = len(coords) == len(pts) and all(
        min(math.dist(q, p) for p in coords) < 0.01 for q in pts
    )
    size = all(float(e.get("r")) >= g["min_radius"] for e in circles)
    palette = np.array([[239, 169, 41], [211, 39, 72]])
    mask = np.zeros((256, 256), np.uint8)
    for col in palette:
        mask |= cv2.inRange(
            np.ascontiguousarray(rgb),
            tuple(map(int, col - 6)),
            tuple(map(int, col + 6)),
        )
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    centres = all(mask[int(y), int(x)] for x, y in pts)
    visible = (
        len(contours) == len(pts)
        and centres
        and all(
            cv2.contourArea(c) >= math.pi * (g["min_radius"] - 1.25) ** 2
            for c in contours
        )
    )
    cells = [a for a in list(root)[1:] if not a.tag.endswith("}circle")]
    frame = root.attrib == dict(width="256", height="256") and len(cells) == len(
        pts
    ) + (g["kind"] == "wheel")
    if g["kind"] == "tiles":
        w = 256 / g["n"]
        frame = frame and all(
            abs(float(e.get("width")) - w) < 0.001
            and abs(float(e.get("height")) - w) < 0.001
            and min(
                math.dist((float(e.get("x")) + w / 2, float(e.get("y")) + w / 2), p)
                for p in pts
            )
            < 0.001
            for e in cells
        )
    else:
        for e, p in zip(cells[-len(pts) :], pts):
            xy = np.array(list(map(float, e.get("points").split()))).reshape(-1, 2)
            frame = (
                frame
                and math.dist(xy.mean(axis=0), p) < 0.01
                and np.ptp(np.linalg.norm(xy - p, axis=1)) < 0.01
            )
    checks = list(map(bool, (position, size, visible, frame)))
    return dict(
        valid=all(checks),
        checks=checks,
        count=len(contours),
        area=int(cv2.countNonZero(mask)),
        consumer=condition,
    )
