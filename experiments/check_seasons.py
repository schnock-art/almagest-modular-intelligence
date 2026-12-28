"""Reconstruct the fifth exhibition from public parameters and seed manifest."""

from m314_store import ROOT, digest
from b31_cli import demo, ornament
from b31_world import flower, display, visual_check, cv, np
import json, sys

base = ROOT / "docs/i31b-gallery"


def check():
    record = json.loads((base / "season-1-trace.json").read_bytes())
    replay = demo(record["calibration"])
    for k, v in replay.items():
        if k != "elapsed_ns":
            assert record[k] == v
    images = []
    for label in ("initial", "obsolete", "recovered", "misled"):
        r = record["frames"][label]
        t = next(x for x in record["events"] if x["tick"] == r["tick"])
        b = (base / r["file"]).read_bytes()
        assert b == flower(t["action"]) and digest(b) == r["sha"]
        assert visual_check(b, t["lab_only"][1]) == t["verified"]
        images.append(display(b, t["lab_only"][1]))
    for a in (0, 3):
        assert (base / f"season-1-ornament-{a}.svg").read_bytes() == ornament(590000, a)
    frames = {
        "sequence": images,
        "ornament": [
            display(ornament(590000, a), m) for a, m in ((0, 0), (0, 3), (3, 3))
        ],
    }
    for label, items in frames.items():
        sheet = np.hstack(items)
        p = base / (label + ".png")
        if sys.argv[1:] == ["--document"]:
            with p.open("xb") as f:
                f.write(cv.imencode(".png", sheet[:, :, ::-1])[1].tobytes())
        assert np.array_equal(cv.imread(str(p))[:, :, ::-1], sheet)
    print("6 vector files, 2 contact sheets and longitudinal trace verified")


if __name__ == "__main__":
    check()
