"""Add reporting metrics for frozen development artifacts; does not fit models."""
import json
import numpy as np
import m31_train as training

path = training.TARGET / "development-results.json"
doc = json.loads(path.read_text(encoding="utf-8"))
before = json.dumps(doc["assessment"], sort_keys=True)
cache = {}
for record in doc["results"]:
    if record["status"] != "ok":
        continue
    condition = record["condition"]
    if condition not in cache:
        transform, radius, input_mode = condition.split("__")
        cache[condition] = training.read_role("selection", radius, input_mode, transform)
    artifact = json.loads((training.ROOT / record["artifact"]).read_text(encoding="utf-8"))
    params = []
    for layer in artifact["layers"]:
        params.append(np.asarray(layer["weights"], dtype=np.float64).reshape(layer["input"],layer["output"]))
        params.append(np.asarray(layer["bias"], dtype=np.float64))
    _, _, input_mode = condition.split("__")
    record["selection"] = training.evaluate(cache[condition],params,record["family"],record["objective"],np.asarray(record["calibration_max_per_pointer_deg"]),np.asarray(record["training_norm_min"]),np.asarray(record["training_norm_max"]),input_mode)
doc["assessment"] = training.assess(doc["results"])
if json.dumps(doc["assessment"], sort_keys=True) != before:
    raise RuntimeError("reporting-only update changed a frozen scientific assessment")
path.write_text(json.dumps(doc, indent=2, allow_nan=False),encoding="utf-8")
