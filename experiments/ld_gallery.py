# SPDX-License-Identifier: MPL-2.0
"""Exhibition XX. Score and draw only consequences in the finite AMI vocabulary."""

from math import sin, cos, pi
from html import escape
from f12_gallery import (
    paper,
    disk,
    curve,
    mark,
    svg,
    raster,
    RED,
    BLUE,
    GOLD,
    WHITE,
    INK,
)
from i_study import send
from ld_infer import paired, session, decode, ROOT
from ld_port import LABELS, deterministic, choose
from ld_review import LOCK

DEST = ROOT / "docs/l4d-gallery"
PARTS = ("art", "edit", "protect")
# Public construction parameters. Cross-checked against private decisions by audit.
PLANS = {
    "Scope rules": (2, 1, 3),
    "Small": (1, 3, 1),
    "Large": (2, 2, 3),
    "Assisted": (2, 1, 3),
    "Supplied": (2, 2, 3),
    "Omission study": (2, 2, None),
}
IDS = (6, 0, 34)


def commission():
    rows = {r["id"]: r for r in paired()}
    return [rows[i] for i in IDS]


def check_private(n):
    banks = [session(n, k) for k in ("small", "large")]
    for j, r in enumerate(commission()):
        f, i = r["f"], r["id"]
        d = deterministic(f, r["text"])
        a, b = [decode(m[i, "single"], f, "single")[0] for m in banks]
        codes = decode(banks[1][i, "four"], f, "four")
        assert (d, a, b, choose(codes, d, LOCK["ranking"]), r["y"]) == tuple(
            p[j] for p in list(PLANS.values())[:5]
        )


def centers(layout):
    if layout == 1:
        return [(40 + 44 * i, 128) for i in range(5)]
    if layout == 3:
        return [(128, 128), (66, 128), (190, 128), (128, 66), (128, 190)]
    return [
        (round(128 + 86 * cos(t)), round((128 if layout == 0 else 170) + 86 * sin(t)))
        for t in [
            (-0.5 + i * 0.4) * pi if layout == 0 else (1.1 + i * 0.2) * pi
            for i in range(5)
        ]
    ]


def plate(plan, changed):
    layout, paint, lock = plan
    m = paper(INK)
    for r in (107, 111, 119):
        m.append(disk(128, 128, r, "none", BLUE if r != 111 else GOLD, 1))
    for j in range(12):
        t = pi * j / 6
        m.append(disk(128 + 115 * cos(t), 128 + 115 * sin(t), 2, GOLD))
    points = centers(layout)
    inks = []
    for j, (x, y) in enumerate(points):
        source = 3 if changed and j == 2 else 0
        col = (GOLD, BLUE, WHITE, RED)[source if source == lock else paint]
        inks.append(col)
        for k in range(6):
            m.append(mark("polygon", curve(x, y, pi * k / 3 + j * 0.22, 21, 4, 4), col))
        m.extend([disk(x, y, 10, INK, GOLD, 1), disk(x, y, 6, col), disk(x, y, 2, INK)])
    return svg(m), points, inks


def gallery(write=False):
    DEST.mkdir(exist_ok=True)
    cards = []
    for i, (name, plan) in enumerate(PLANS.items()):
        pics = []
        for changed in (False, True):
            data, points, inks = plate(plan, changed)
            file = f"night-{i}-{int(changed)}.svg"
            path = DEST / file
            if write:
                with path.open("xb") as fp:
                    fp.write(send(["ld", file], data)[1])
            if path.read_bytes() != data:
                raise ValueError("untrusted plate")
            rgb = raster(data)
            assert len(set(points)) == 5
            for (x, y), ink in zip(points, inks, strict=True):
                assert bytes(rgb[y, x + 4]).hex() == ink[1:].lower()
            same = data == plate(PLANS["Supplied"], changed)[0]
            pics.append(
                f'<figure><img alt="{name} five lamps" src="{file}"><figcaption>{"Same pixels" if same else "Diverges"} from supplied design</figcaption></figure>'.replace(
                    "Same pixels from", "Same pixels as"
                )
            )
        words = " / ".join(
            LABELS[k][x] if x is not None else "no lock" for k, x in zip(PARTS, plan)
        )
        cards.append(
            f"<article><h2>{name}</h2>{''.join(pics)}<details><summary>{words}</summary>Layout / repaint / preserve. {['Literal colour order reverses the edit.', 'Three changed roles.', 'All roles recovered.', 'The lexical tie-break breaks the correction.', 'Assigned intention.', 'Scripted loss of the exclusion.'][i]}<p>Centres {points}</p></details></article>"
        )
    request = " ".join(escape(r["text"]) for r in commission())
    html = (
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>One Intention, Many Minds</title>
<style>body{background:#101925;color:#f4e8d1;max-width:1080px;margin:5vw auto;padding:1em;font:18px/1.5 Georgia}h1{font-size:clamp(36px,6vw,76px);line-height:1;margin:.35em 0}header,small,summary{color:#efbc65}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(278px,1fr));gap:18px}article{border-top:1px solid #cd9c56;padding:.7em}figure{margin:0}img{width:100%}summary,label{cursor:pointer}figcaption{font:14px system-ui;margin:10px 0}figure+figure,#shift:checked~section figure:first-of-type{display:none}#shift:checked~section figure+figure{display:block}label{display:inline-block;padding:18px}h2{margin:.3em 0}</style>
<header>XX &nbsp; / &nbsp; NODIAN OBSERVATORY</header><h1>One Intention, Many Minds</h1><small>FIVE NIGHT BLOOMS &nbsp; / &nbsp; THREE SEPARATE READINGS</small><p>"""
        + request
        + """</p>All five begin amber. Toggle a violet lamp to see whose protection survives. Open a caption for construction details. Blue stands for teal and red for violet.
<br><input type="checkbox" id="shift"><label for="shift">Introduce violet at lamp III</label><section>"""
        + "".join(cards)
        + """</section><p>Median GPU call times per clause in this study were 57 ms small, 102 ms large and 173 ms assisted (generation only). Six curved petals per lamp, checked at five cores. The final study is a scripted omission.</p></html>"""
    )
    path = DEST / "index.html"
    if write:
        with path.open("x", encoding="utf8", newline="\n") as fp:
            fp.write(html)
    assert path.read_text(encoding="utf8") == html
    return str(path)


if __name__ == "__main__":
    check_private("1")
    print(gallery(True))
