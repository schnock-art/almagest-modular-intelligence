# SPDX-License-Identifier: MPL-2.0
"""Rebuild old B2.2 raw keys and check parser decisions without revealing wording."""
import json
import sqlite3
from collections import Counter
from pathlib import Path
import os
from b22_review import MODELS, VERSION, prompt, key
from e42_local import payload

def audit():
    model="gemma3:4b"
    pin=MODELS["models"][model]["digest"]
    sig=key([VERSION,model,pin,5522])
    path=Path(os.environ["LOCALAPPDATA"])/"Almagest/SemanticReview"/sig[:16]/"reviews.sqlite3"
    db=sqlite3.connect(path.as_uri()+"?mode=ro",uri=True)
    counts=Counter()
    def lookup(row,method,readings=None):
        q,schema=prompt(row,method,readings)
        req=payload(model,"gpu",q,192,fmt=schema)
        req["options"]["seed"]=5522
        raw=json.loads(db.execute("select body from raw where id=?",(key([sig,req]),)).fetchone()[0])
        assert raw["model"]==pin and raw["vram"]>0
        counts[method+"/"+raw["done_reason"]]+=1
        return json.loads(raw["response"]) if raw["done_reason"]=="stop" else {}
    for stage,body in db.execute("select stage,body from judgments"):
        record=json.loads(body)
        row=record["source"]
        counts[stage]+=1
        if row["text"] is None: continue
        reads=lookup(row,"blind").get("readings")
        for method in ("direct","reconstructed"):
            obj=lookup(row,method,reads) if method=="direct" or reads else {}
            assert (obj or "insufficient information")==record["verdicts"][method]
            if row["text"]==row["reference"]:
                counts["identical/"+method+"/"+obj.get("judgment","missing")]+=1
    db.close()
    return counts

if __name__=="__main__": print(audit())
