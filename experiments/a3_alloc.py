"""Emit the frozen scale inputs for the separate heap diagnostic."""
import json
from a3_tasks import history, targets

if __name__ == "__main__":
    rows = history(97001, 4)
    src = next(r for r in rows if r["recipe"] == "box")
    bad = next(r for r in rows if r["example"]["goal"] == "precedes")
    bad["example"]["revision"] = 0
    print(json.dumps([src, bad, targets(97001)[2]["problem"]]))
