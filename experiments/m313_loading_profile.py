"""Separately measure warm verified archive-model loading; no scenes are generated."""
import csv
import pathlib
import statistics
import time
import m311_verify_archive as archive

ROOT=pathlib.Path(__file__).resolve().parents[1]
start=time.perf_counter_ns()
manifest,_=archive.verify_archive()
verification_ns=time.perf_counter_ns()-start
rows=[]
for item in manifest["artifacts"]:
    samples=[]
    for _ in range(3):
        start=time.perf_counter_ns()
        model=archive.load_bound_model(archive.DEFAULT_ARCHIVE,item)
        samples.append(time.perf_counter_ns()-start)
        if model["family"]!=item["family"]:raise RuntimeError("model identity mismatch")
    rows.append({"condition":item["condition"],"family":item["family"],"objective":item["objective"],"seed":item["seed"],"shuffled":item["shuffled"],"artifact_sha256":item["sha256"],"warm_verified_load_median_ns":statistics.median(samples),"warm_verified_load_min_ns":min(samples),"warm_verified_load_max_ns":max(samples)})
path=ROOT/"target/m313-rehearsal-v2/warm-verified-loads.csv"
path.parent.mkdir(parents=True,exist_ok=True)
with path.open("x",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print("full archive verification ns",verification_ns,"model loads",len(rows),"wrote",path)
