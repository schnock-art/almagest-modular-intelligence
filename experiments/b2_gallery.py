# SPDX-License-Identifier: MPL-2.0
"""XXI. Approved original demonstration only, never display an arbitrary cache entry."""

from math import sin, tau
from f12_gallery import (
    paper,
    mark,
    disk,
    curve,
    svg,
    raster,
    INK,
    BLUE,
    GOLD,
    RED,
    WHITE,
)
from i_study import send
from b2_store import Store
from b2_model import ROOT
from b2_quality import normal

DEST = ROOT / "docs/b2-gallery"


def flower(i, col):
    x = 48 + 80 * i
    y = [111, 76, 126][i]
    m = [mark("line", [x, y, x, 224], "none", BLUE, 3)]
    for j in (-1, 1):
        m.append(
            mark(
                "polygon", curve(x, 194 + j * 10, -1.57 + j * 0.84, 36, 7, j * 3), BLUE
            )
        )
    for k in range(8):
        m.append(mark("polygon", curve(x, y, tau * k / 8 + 0.14 * i, 36, 8, 4), col))
    return m + [disk(x, y, 11, INK), disk(x, y, 7, col), disk(x, y, 3, WHITE)]


def scene(colors):
    m = paper(INK)
    for j in range(9):
        m.append(disk(28 + 25 * j, 24 + 6 * sin(j), 2, GOLD))
    for j, c in enumerate(colors):
        m += flower(j, c)
    m.append(mark("line", [20, 226, 236, 226], "none", GOLD, 2))
    return svg(m)


def show(write=False, path=None):
    DEST.mkdir(exist_ok=True)
    s = Store(path)
    out = []
    try:
        for idx, c in enumerate(
            ((RED, GOLD, RED), (RED, GOLD, RED), (RED, GOLD, BLUE))
        ):
            ids = []
            for n, color in enumerate(c):
                h, v = s.get(
                    "gallery-flower",
                    dict(version=1, n=n, color=color),
                    lambda: color == RED,
                )
                assert v == (color == RED)
                ids.append(h)
            h, ref = s.get(
                "garden", dict(rule="red", version=1), lambda: c.count(RED), ids
            )
            if ref != [2, 2, 1][idx]:
                raise ValueError("unexpected demonstration")
            data = scene(c)
            name = f"garden-{int(idx == 2)}.svg"
            p = DEST / name
            if write and idx != 1:
                with p.open("xb") as fp:
                    fp.write(send(["b2", name], data)[1])
            if p.read_bytes() != data:
                raise ValueError("untrusted bytes")
            rgb = raster(data)
            assert (
                sum(
                    bytes(rgb[y, x + 5]).hex() == RED[1:].lower()
                    for x, y in [(48, 111), (128, 76), (208, 126)]
                )
                == ref
            )
            out.append(dict(count=ref, except_red=3 - ref))
        assert normal("Select red flowers") != normal("Select flowers except red")
        return dict(studio=str(DEST / "index.html"), visits=out, stats=s.stats)
    finally:
        s.close()


if __name__ == "__main__":
    print(show(True))
