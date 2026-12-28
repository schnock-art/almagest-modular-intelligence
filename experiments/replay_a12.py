"""Replay frozen A1.2 windows using an archived matching release after CLI changes."""

import sys, json
from pathlib import Path
import a12


def replay(folder, n):
    wanted = json.loads((a12.ROOT / "docs/a12-results.json").read_bytes())
    a12.AMI, a12.BENCH, a12.ALLOC = [
        folder / name for name in ("ami.exe", "a12-bench.exe", "a12-alloc.exe")
    ]
    if a12.key() != wanted["key"]:
        raise ValueError("original A1.2 release required")
    if a12.review(n) != wanted:
        raise ValueError("A1.2 summary changed")
    from audit_a12 import audit, finite
    import subprocess

    with subprocess.Popen(
        [a12.BENCH], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as w:
        audit(n, w)
        finite(w)
        w.stdin.close()
        assert w.wait() == 0


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("assertions required")
    replay(Path(sys.argv[1]), 1)
