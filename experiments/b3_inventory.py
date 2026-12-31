# SPDX-License-Identifier: MPL-2.0
"""Read-only release reconciliation. No text is sent to a solver."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from external_language import sources, verify, LICENSE
from b3_exam import ROOT

def inventory():
    records={}
    for name in ("massive","tm1","tm4","sgd","gsm8k"):
        folder=Path(os.environ["LOCALAPPDATA"])/"Almagest/ExternalLanguage"/name
        manifest=json.loads((folder/"manifest.json").read_bytes())
        with sqlite3.connect((folder/"index.sqlite3").as_uri()+"?mode=ro",uri=True) as db:
            assert json.loads(db.execute("select * from registration").fetchone()[0])==manifest
            assert db.execute("pragma quick_check").fetchone()[0]=="ok"
        pins=list(sources(name))
        assert manifest["license"]==LICENSE[name] and set(manifest["files"])=={s[0] for s in pins}
        for f,url,n,up in pins:
            meta=manifest["files"][f]
            assert (meta["url"],meta["bytes"],meta["upstream"])==(url,n,up)
            assert verify((folder/f).read_bytes(),n,up)==meta["sha256"]
        records[name]=dict(release=manifest["release"],verified_files=len(pins),use="quarantined")
    return records
if __name__=="__main__": print(json.dumps(inventory()))
