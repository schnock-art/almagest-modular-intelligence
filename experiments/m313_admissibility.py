"""Manifest-only structural receiver feasibility for all paired M3.1 artifacts."""
import csv
import pathlib
import m311_verify_archive as archive

root=pathlib.Path(__file__).resolve().parents[1]
manifest,_=archive.verify_archive()
rows=[]
for a in manifest["artifacts"]:
    if a["shuffled"]:continue
    total=sum(a["calibration_max_per_pointer_deg"])
    # Source allowances and receiver allowance are positive for valid observations.
    below_possible=total<10.0
    above_possible=total<170.0
    rows.append({"condition":a["condition"],"family":a["family"],"objective":a["objective"],"seed":a["seed"],"sha256":a["sha256"],"allowance_sum_deg":total,"receiver_below_not_ruled_out":below_possible,"receiver_at_or_above_not_ruled_out":above_possible,"neither_possible":not below_possible and not above_possible})
with (root/"docs/m3.1.3-admissibility.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
subset=[r for r in rows if r["condition"].startswith("nonlinear_shear__variable__")]
print("paired records",len(rows),"variable nonlinear records",len(subset),"below impossible",sum(not r["receiver_below_not_ruled_out"] for r in subset),"neither possible",sum(r["neither_possible"] for r in subset))
for family in ("linear","relu64x2"):
    x=[r for r in subset if r["family"]==family]
    print(family,"records",len(x),"unique artifacts",len({r['sha256'] for r in x}),"neither possible",sum(r["neither_possible"] for r in x))
