# SPDX-License-Identifier: MPL-2.0
"""Separate entry point because the sealed LG4 campaign pins its own runner."""

import hashlib
import msvcrt
import os
import sys
from pathlib import Path
from urllib.request import urlopen

import lg4_external as adapter
from lg4 import pack, require

LICENSE = "https://wordnetcode.princeton.edu/3.0/LICENSE"
PIN = "7731175a77952e259390b496fab905e57118b8d19ad3a8383c67eee724ff443f"


def recover(base):
    folder = base / "public"
    folder.mkdir(exist_ok=True)
    notice = folder / "princeton-3.0.txt"
    receipt = folder / (notice.name + ".json")
    if not notice.exists():
        with urlopen(LICENSE, timeout=60) as response:
            data = response.read(65536)
        require(hashlib.sha256(data).hexdigest() == PIN, "Princeton licence drift")
        temp = notice.with_suffix(".partial")
        temp.write_bytes(data)
        temp.replace(notice)
    require(hashlib.sha256(notice.read_bytes()).hexdigest() == PIN, "notice drift")
    if not receipt.exists():
        temp = receipt.with_suffix(".partial")
        temp.write_bytes(pack([LICENSE, PIN]))
        temp.replace(receipt)
    # Preserve original receipt semantics and any earlier HTML acquisition.
    adapter.URLS = {
        notice.name: LICENSE,
        **{k: v for k, v in adapter.URLS.items() if k != "princeton.html"},
    }
    adapter.external(base, "Fetch")
    print("Verified notices and Wordnet XML in", folder, flush=True)
    if sys.argv[1:] == ["External"]:
        adapter.external(base, "External")


if __name__ == "__main__":
    require(sys.argv[1:] in (["Fetch"], ["External"]), "choose Fetch or External")
    root = (Path(os.environ["LOCALAPPDATA"]) / "Almagest/LG4-1.1").resolve()
    require(not any((p / ".git").exists() for p in (root, *root.parents)))
    root.mkdir(exist_ok=True, parents=True)
    with (root / "writer.lock").open("a+b") as lock:
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        recover(root)
