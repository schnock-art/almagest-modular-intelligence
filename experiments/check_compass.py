"""Public fourth exhibition replay and optional documentation contact sheet."""

import json, sys
from m314_store import ROOT, digest
from env_lab import transform, render, verify, cv, np, mark, svg, INK, WHITE, RED
from env_trial import decide
from audit_env import signature

here = ROOT / "docs/i31-gallery"


def audit():
    info = json.loads((here / "compass-1-trace.json").read_bytes())
    views = {}
    for label in (
        "clean",
        "shift",
        "hidden",
        "relative",
        "5",
        "8",
        "10",
        "measurement",
    ):
        r = info[label]
        t = r["intention"]
        state = (0, 0) if label in ("clean", "hidden") else (12, 1)
        d = decide(t, state, r["prior"], "active", 450031)
        actual = json.loads(json.dumps(signature(d)))
        assert actual == signature(r["decision"])
        if label == "measurement":
            assert d["action"] == (t["raw"][1] - t["raw"][0]) / 2
            continue
        b = (here / r["file"]).read_bytes()
        assert b == render(t, d["action"]) and digest(b) == r["verification"]["sha"]
        consumer = (6, 1) if label == "hidden" else state
        assert (
            verify(t, b, consumer)["ok"]
            == (label != "hidden")
            == r["verification"]["ok"]
        )
        views[label] = transform(b, consumer)
    assert (here / info["marker"]).read_bytes() == svg(
        [mark("rect", [0, 0, 256, 256], INK), mark("rect", [110, 110, 36, 36], WHITE)]
    )
    assert (here / info["patch"]).read_bytes() == svg(
        [mark("rect", [0, 0, 256, 256], RED)]
    )
    # Documentation only. No pixels are redrawn or adjusted.
    for title, labels in [
        ("observed", ["clean", "shift", "hidden"]),
        ("orders", ["5", "8", "10"]),
    ]:
        rgb = np.hstack([views[l] for l in labels])
        path = here / (title + ".png")
        if sys.argv[1:] == ["--document"]:
            with path.open("xb") as f:
                f.write(cv.imencode(".png", rgb[:, :, ::-1])[1].tobytes())
        assert np.array_equal(cv.imread(str(path))[:, :, ::-1], rgb)
    print("9 vectors, 2 observed contact sheets and 8 decisions verified")


if __name__ == "__main__":
    audit()
