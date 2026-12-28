"""Public gallery replay without private checkpoints or publication."""

import json, math
from xml.etree import ElementTree as ET
from m314_store import ROOT, digest
from i_studio import art, imagine, svg, build, raster, brief, sense
from i_consumer import judge

home = ROOT / "docs/i12-gallery"


def check(name, b):
    actual = (home / f"studio-{name}.svg").read_bytes()
    if b != actual or raster(b).std() < 10:
        raise ValueError(name)
    return ET.fromstring(b)


def audit():
    data = json.loads((home / "studio-2-trace.json").read_bytes())
    g = brief("wheel", 12, 100)
    trace = imagine(g)
    assert data["goal"] == g and trace["selected"] == data["selected"]
    for i, p in enumerate(trace["predictions"]):
        old = data["predictions"][i]
        assert all(v == old[k] for k, v in p.items() if k != "ns")
        b = svg(build(g, p["candidate"]))
        if i < 4:
            check(f"2-preview-{i}", b)
        if i == trace["selected"]:
            check("2-chosen", b)
            assert (
                digest(b) == data["observed"]["sha"]
                and judge(g, b) == data["observed"]["verdict"]
            )
    g = brief("gasket", 3, 100)
    d = imagine(g)
    b = svg(build(g, d["predictions"][d["selected"]]["candidate"]))
    check("gasket", b)
    assert judge(g, b)["valid"]
    g = brief("mirror", 6, 100)
    for item in data["controlled_layer_example"]:
        b = svg(build(g, item["candidate"]))
        check("2-" + item["name"], b)
        assert sense(raster(b)) == item["obs"] and judge(g, b) == item["verification"]
        assert item["verification"]["valid"] == (item["name"] == "after")
    for k, count in (("bloom", 50), ("tree", 64), ("weave", 61), ("spiral", 10)):
        root = check("2-" + k, art(k))
        assert len(root) == count
        if k == "tree":
            for i, e in enumerate(list(root)[1:]):
                a, b, c, d = [float(e.get(key)) for key in ("x1", "y1", "x2", "y2")]
                assert (
                    math.hypot(c - a, d - b) > 11
                    and min(a, b, c, d) >= 0
                    and max(a, b, c, d) <= 256
                )
        if k == "bloom":
            for i in range(4):
                ps = [
                    list(map(float, e.get("points").split()))
                    for e in list(root)[1 + 12 * i : 13 + 12 * i]
                ]
                angles = sorted(math.atan2(p[5] - 128, p[4] - 128) for p in ps)
                assert all(
                    abs(b - a - math.pi / 6) < 0.001 for a, b in zip(angles, angles[1:])
                )
    print("12 SVGs reproduced, predictions and observations checked")


if __name__ == "__main__":
    audit()
