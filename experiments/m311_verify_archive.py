"""Verify the saved original M3.1 experiment without loading any dataset."""
import argparse
import hashlib
import json
import pathlib

root=pathlib.Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--archive",type=pathlib.Path,default=root/"archives"/"m31-2026-12-25")
parser.add_argument("--restored",type=pathlib.Path)
args=parser.parse_args()
archive=args.archive
manifest=json.loads((archive/"m3.1-selection.json").read_text(encoding="utf-8"))
directory=archive/"target-m31"
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
for artifact in manifest["artifacts"]:
    path=directory/pathlib.PureWindowsPath(artifact["artifact"]).name
    if sha(path)!=artifact["sha256"]:raise RuntimeError(f"artifact mismatch: {path}")
for name,expected in manifest["data_sha256"].items():
    if sha(directory/name)!=expected:raise RuntimeError(f"record mismatch: {name}")
checksums=json.loads((archive/"original-files-sha256.json").read_text(encoding="utf-8"))
for name,expected in checksums.items():
    if sha(archive/name)!=expected:raise RuntimeError(f"archive file mismatch: {name}")
if args.restored is not None:
    for original in directory.iterdir():
        if original.is_file() and sha(args.restored/original.name)!=sha(original):
            raise RuntimeError(f"restored copy mismatch: {original.name}")
print(f"Verified {len(manifest['artifacts'])} manifest artifacts and {len(checksums)} archived files.")
