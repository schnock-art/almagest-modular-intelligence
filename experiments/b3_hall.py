# SPDX-License-Identifier: MPL-2.0
"""Render approved aggregate evidence only."""
import json
from html import escape
from pathlib import Path
import sys


def render(folder):
    def read(name):
        path = folder / (name + ".json")
        return json.loads(path.read_bytes()) if path.exists() else {}
    data = read("benchmark-results")
    config = data["config"]
    out = ["""<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width, initial-scale=1">
<title>The Nodian Examination Hall</title>
<style>
body{margin:4vw auto;max-width:65rem;padding:1rem;font:1rem/1.6 system-ui;color:#18302b;background:#fcfaf5}
h1,h2{font-family:Georgia,serif;color:#104e49}h1{font-size:2.4rem}
table{width:100%;border-collapse:collapse}td,th{border-bottom:1px solid #c2cec8;padding:.5rem;text-align:left}
input{font:inherit;padding:.4rem}summary{cursor:pointer}section{overflow:auto}pre{white-space:pre-wrap}
</style><main><h1>The Nodian Examination Hall</h1>"""]
    out.append(f"<p>{escape(config['snapshot'])} · {config['profile']} · {data['cases']} fixed synthetic tasks</p>")
    out.append("""<label>Filter family or route <input type=search oninput="for(const r of document.querySelectorAll('tbody tr'))r.hidden=!r.innerText.toLowerCase().includes(this.value.toLowerCase())"></label>
<section><table><thead><tr><th>Family<th>Route<th>Verified<th>Eligible<th>Committed<th>Wrong<th>Seconds</thead><tbody>""")
    for r in data["rows"]:
        route = "A · typed" if r["route"] == "A" else "B · English"
        out.append(f"<tr><td>{escape(r['family'])}<td>{route}<td>{r['verified']}<td>{r['eligible']}<td>{r['committed']}<td>{r['incorrect_acceptance']}<td>{r['seconds']:.5f}</tr>")
    out.append("</tbody></table></section><p>Angles include process launch. Scene routes run in process. Fixed census, no sampling interval. Energy unavailable.</p>")
    out.append(f"<h2>Language boundary</h2><p>Supplying the goal recovered {data['recovery_supplied_scene']} failed English requests with the same scene.</p>")
    out.append("""<details><summary>Inspect a synthetic example</summary>
    <p>Give the tally of red objects left of the sphere?</p>
    <p>The baseline rejects the opening phrase before binding. The typed route filters red objects left of the unique sphere and counts the matches.</p></details>""")
    vision = read("perception-results")
    memory = read("memory-results")
    out.append("<h2>Matched controls</h2>")
    if vision:
        diff,n = vision["F08"]
        out.append(f"<p>Replacing supplied row text with OCR cost {diff} net successes across {n} synthetic displays. Both arms share segmentation.</p>")
    else:
        out.append("<p>Perception unavailable.</p>")
    if memory and memory["F12"] is not None:
        out.append(f"<p>Validated LRU wall saving including startup {memory['F12']:.1%} across {memory['paired_blocks']} paired lifetimes.</p>")
    else:
        out.append("<p>Retention saving unavailable.</p>")
    for title, obj in [("Department coverage",data["departments"]),("Paired changes",read("comparison-manifest").get("paired"))]:
        out.append(f"<h2>{title}</h2><pre>{escape(json.dumps(obj,indent=2)) if obj else 'Unavailable'}</pre>")
    out.append("</main></html>")
    (folder/"hall.html").write_text("".join(out),encoding="utf8")


if __name__=="__main__":
    render(Path(sys.argv[1]))
