"""Verify the saved M3.1.3 test rehearsal without generating observations."""
import argparse
import hashlib
import json
import pathlib

ROOT=pathlib.Path(__file__).resolve().parents[1]
SEALED_LIST_SHA256="2d99dbbfdfc7670961105b509d9e3091dc6ee88c95229ee8880d529bee885c70"
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--archive",type=pathlib.Path,default=ROOT/"archives/m313-test-rehearsal-v1")
    directory=parser.parse_args().archive
    blob=(directory/"archive-checksums.json").read_bytes()
    if hashlib.sha256(blob).hexdigest()!=SEALED_LIST_SHA256:raise ValueError("rehearsal checksum list differs from sealed record")
    hashes=json.loads(blob)
    for name,digest in hashes.items():
        if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=digest:raise ValueError("rehearsal file mismatch: "+name)
    manifest=json.loads((directory/"manifest.json").read_text(encoding="utf-8"))
    if len(manifest["conditions"])!=16:raise ValueError("incomplete condition manifest")
    for entry in manifest["conditions"].values():
        name=pathlib.PureWindowsPath(entry["path"]).name
        if hashes.get(name)!=entry["sha256"]:raise ValueError("condition manifest mismatch: "+name)
    print(f"Verified {len(hashes)} rehearsal files and all 16 condition hashes.")
if __name__=="__main__":main()
