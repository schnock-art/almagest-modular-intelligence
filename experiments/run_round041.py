# SPDX-License-Identifier: MPL-2.0
"""Operator guard and offline paired decisions for Round 041."""

from pathlib import Path
import sys
import json
from l5d1_run import manifest, read, run, SIZES, msvcrt, os


def classify(interval, target):
    if interval is None:
        return "unavailable"
    _, low, high = interval
    if low > target:
        return "supported"
    if target == 0.02:
        if low >= -0.02 and high <= 0.02:
            return "equivalent"
        if high < -0.02:
            return "inferior"
    return "unsupported" if high < target else "inconclusive"


def report(root, profile):
    summaries = [
        read(root / (p + "-summary.json")) for p in ("Primary", "Confirmation")
    ]
    for label, k, target in [
        ("H1", "H1", 0.02),
        ("H2", "F04", 0.8),
        ("H3", "F05", 0.02),
        ("H4", "F08", 0.02),
    ]:
        results = [classify(s[k], target) for s in summaries]
        decision = results[0] if results[0] == results[1] else "inconclusive"
        if "unavailable" in results:
            decision = "unavailable"
        print(
            label,
            "descriptive" if profile in ("Smoke", "Standard") else decision,
            [s[k] for s in summaries],
        )
    print("H4 interaction budget only. Matched compute and H5 through H8 unavailable.")


def main(mode, profile):
    if profile not in SIZES:
        raise ValueError(profile)
    root = Path(os.environ["LOCALAPPDATA"]) / "Almagest" / "L5D1-v1" / profile
    root.mkdir(parents=True, exist_ok=True)
    pinned = json.loads(Path("docs/l5d1-lock.json").read_text())
    if manifest(profile)["files"] != pinned["files"]:
        raise ValueError("Source drift")
    with (root / "run.lock").open("a+b") as f:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        if mode in (
            "Inventory",
            "Challenges",
            "Preflight",
            "Develop",
            "Train",
            "Select",
        ):
            run(root, mode, profile)
            return
        if mode == "Resume":
            run(root, "Preflight", profile)
            for phase, file in [
                ("Develop", "development.json"),
                ("Train", "selection.json"),
                ("Select", "selection.json"),
                ("Lock", "lock.json"),
            ]:
                if not (root / file).exists():
                    run(root, phase, profile)
        if mode == "Lock":
            run(root, mode, profile)
        lock = read(root / "lock.json")
        if lock["weights"] != pinned["weights"] or any(
            lock["choices"][k] != v for k, v in pinned["selected"].items()
        ):
            raise ValueError("Development lock mismatch. Preserve local evidence.")
        if mode == "Lock":
            return
        if mode == "Resume":
            for phase in ("Primary", "Confirmation", "Audit"):
                run(root, phase, profile)
        else:
            run(root, mode, profile)
        if mode in ("Resume", "Analyze", "Audit"):
            report(root, profile)


if __name__ == "__main__":
    main(*sys.argv[1:])
