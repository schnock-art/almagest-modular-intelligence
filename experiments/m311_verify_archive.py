"""Verify the archive against the committed M3.1 manifest and bind its metadata."""
import argparse
import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_ARCHIVE = ROOT / "archives" / "m31-2026-12-25"
ORIGINAL_COMMIT = "3780104cc3b755a32dacad16b9204d3da1db14c2"
CHECKSUM_LIST_SHA256 = "618df51e62fe2c5dedc50c7a1d1a96143c2b3ffce4ddd7bc6fcc444dbdaa4e8e"

def sha(data):
    return hashlib.sha256(data).hexdigest()

def bind_records(manifest,doc):
    if doc["selected"] != manifest["selected"]: raise ValueError("selection identity mismatch")
    records={r["artifact"]:r for r in doc["results"] if r.get("status")=="ok"}
    fields=("artifact","sha256","condition","family","objective","seed","shuffled","parameter_count","artifact_bytes","calibration_max_per_pointer_deg","training_norm_min","training_norm_max")
    if len(records)!=len(manifest["artifacts"]): raise ValueError("artifact record count mismatch")
    for item in manifest["artifacts"]:
        record=records.get(item["artifact"])
        if record is None or any(record[k]!=item[k] for k in fields): raise ValueError(f"unbound artifact/calibration metadata: {item['artifact']}")
    return records

def verify_archive(archive=DEFAULT_ARCHIVE, restored=None):
    """Return committed manifest and its bound development records; generate no data."""
    archive=pathlib.Path(archive)
    original=subprocess.run(["git","show",ORIGINAL_COMMIT+":docs/m3.1-selection.json"],cwd=ROOT,check=True,capture_output=True).stdout
    archived=(archive/"m3.1-selection.json").read_bytes().replace(b"\r\n",b"\n")
    if archived != original:
        raise ValueError("archive selection manifest differs from committed original")
    manifest=json.loads(original)
    directory=archive/"target-m31"
    for artifact in manifest["artifacts"]:
        path=directory/pathlib.PureWindowsPath(artifact["artifact"]).name
        payload=path.read_bytes()
        if sha(payload)!=artifact["sha256"]: raise ValueError(f"artifact mismatch: {path}")
        model=json.loads(payload)
        if (model["family"],model["objective"],model["protocol_commit"]) != (artifact["family"],artifact["objective"],manifest["protocol_commit"]):
            raise ValueError(f"artifact metadata mismatch: {path}")
    for name,expected in manifest["data_sha256"].items():
        if sha((directory/name).read_bytes())!=expected: raise ValueError(f"record mismatch: {name}")
    checksum_bytes=(archive/"original-files-sha256.json").read_bytes()
    if sha(checksum_bytes)!=CHECKSUM_LIST_SHA256: raise ValueError("archive checksum list differs from sealed original")
    checksums=json.loads(checksum_bytes)
    for name,expected in checksums.items():
        if sha((archive/name).read_bytes())!=expected: raise ValueError(f"archive file mismatch: {name}")
    if restored is not None:
        for original_file in directory.iterdir():
            if original_file.is_file() and sha((pathlib.Path(restored)/original_file.name).read_bytes())!=sha(original_file.read_bytes()):
                raise ValueError(f"restored copy mismatch: {original_file.name}")
    doc=json.loads((directory/"development-results.json").read_text(encoding="utf-8"))
    records=bind_records(manifest,doc)
    return manifest, records

def load_bound_model(archive, item):
    """Rebind all metadata to the committed manifest and recheck bytes at use."""
    committed=json.loads(subprocess.run(["git","show",ORIGINAL_COMMIT+":docs/m3.1-selection.json"],cwd=ROOT,check=True,capture_output=True).stdout)
    expected=next((a for a in committed["artifacts"] if a["artifact"]==item.get("artifact")),None)
    if item!=expected: raise ValueError("model metadata differs from committed manifest")
    path=pathlib.Path(archive)/"target-m31"/pathlib.PureWindowsPath(item["artifact"]).name
    payload=path.read_bytes()
    if sha(payload)!=item["sha256"]: raise ValueError("model changed after verification")
    return json.loads(payload)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--archive",type=pathlib.Path,default=DEFAULT_ARCHIVE)
    parser.add_argument("--restored",type=pathlib.Path)
    args=parser.parse_args()
    manifest,_=verify_archive(args.archive,args.restored)
    print(f"Verified committed manifest, {len(manifest['artifacts'])} artifacts and their calibration metadata.")

if __name__=="__main__": main()
