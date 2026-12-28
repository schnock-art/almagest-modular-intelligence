"""Reproduce public artwork and confidence without any private checkpoint."""

import json
from m314_store import ROOT, digest
from j_cli import reef
from j_garden import goal, draw_garden, tapestry, svg, scene, raster
from j_policy import allocate
from j_observer import observe

home = ROOT / "docs/i34-gallery"
data = json.loads((home / "garden-1-record.json").read_bytes())


def check(info, b):
    assert (
        b == (home / info["file"]).read_bytes()
        and digest(b) == info["sha"]
        and raster(b).std() > 8
    )
    if "observed" in info:
        assert observe(g, b) == info["observed"]


check(data["botanical"], draw_garden(304))
check(data["reef"], reef())
check(data["tapestry"], tapestry(2))
a = data["allocation"]
g = goal(190031, "vine", "native")
assert g == a["goal"]
decision, c = allocate(g, a["support"], "adaptive", 8, True)
assert c == a["selected"]
for key in ("index", "n", "simulations", "confidence", "candidates"):
    assert a["decision"][key] == decision[key]
for i, c in enumerate(decision["candidates"]):
    check(data[str(i)], svg(scene(g, c)))
    assert all(
        v == a["decision"]["predictions"][i][k]
        for k, v in decision["predictions"][i].items()
        if k != "ns"
    )
for step in data["revision"]:
    b = svg(scene(g, step["parameters"]))
    check(step, b)
    assert observe(g, b) == step["observation"]
assert [s["observation"]["valid"] for s in data["revision"]] == [False, True]
print("11 SVGs, selection, confidence and controlled revision reproduced")
