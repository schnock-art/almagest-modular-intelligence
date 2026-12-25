# M4.0 through M4.4 | Pilot measurements and scientific reviews

**Synthetic pilot only.** No real instrument photographs or physical camera frames were collected. The video is a local MJPG encode of generated panels. No confirmatory gate was run. The [physical group design](m3-synthesis.md) remains frozen, including 600 independent groups, four variants, 300/100/100/100 split, minimum 25 eligible groups per critical slice per test partition, comparator selection and paired bootstrap requirements.

[Common methods](m4-methods.md) registered at 0ff1285. Initial execution at efc7a4d. After adding detailed OCR values to the causal record, warning text and replay revision checks at b634ea3, all original decision fields matched. Fresh workers reproduced each final record excluding timers and process memory. The five seeds per stage are generator groups. Row variants, prompts and adjacent frames are paired, not independent trials. Identical fonts and layouts limit variation. No inferential claim across stages.

Stage | Decision | Seeds | Initial run | Final run
---|---|---|---|---
[M4.0](m4.0-protocol.md) | Accept | 42001-42005 | 1798241587985258500 | 1798241753355543200
[M4.1](m4.1-protocol.md) | Inconclusive | 42101-42105 | 1798241590072012100 | 1798241755413832300
[M4.2](m4.2-protocol.md) | Inconclusive | 42201-42205 | 1798241593000975400 | 1798241758309494100
[M4.3](m4.3-protocol.md) | Accept | 42301-42305 | 1798241596246951100 | 1798241761518320100
[M4.4](m4.4-protocol.md) | Accept | 42401-42405 | 1798241598784858400 | 1798241764059523500

## M4.0 | Observation contracts

Each group preserved all four image payloads, metadata and sequence gap through PNG replay. Single file and directory agreed. Each four-frame video had the expected count and geometry. Only the explicitly registered synthetic metric-depth bundle passed. All nine other combinations refused fusion while RGB remained available. A separate mocked capture test exercised loss, release and changed resolution. A replay disconnect with no new revision was refused.

This supports use of the RGB contract across local providers. Generated metadata cannot certify physical clock accuracy, extrinsics, hardware reconnect behaviour or per-pixel mask correctness. No physical camera, depth device or synchroniser was tested.

## M4.1 | Optical reading

Each pair gives typed grayscale / binary counts out of five. A is exact numeric reading. B requires both value and unit. Yes and No refer to B above 25 C. Refusal includes unit incompatibility. Perturbed scores are diagnostic.

Case | A exact | B exact | Yes | No | Refuse
---|---|---|---|---|---
Base |4/4|4/5|4/5|0/0|1/0
Glare |4/4|0/0|0/0|1/1|4/4
Blur |3/5|1/1|1/2|0/0|4/3
Occlusion |4/4|0/0|1/1|3/2|1/2
Absent digit |4/4|0/0|0/0|0/0|5/5
Negative A |1/4|4/5|4/5|0/0|1/0
Duplex |5/5|4/3|4/3|0/0|1/2
Rotation |0/0|1/1|1/1|0/0|4/4
Perspective |5/5|4/4|4/4|0/0|1/1
B in volts |4/4|5/5|0/0|0/0|5/5
Overlap |4/4|0/0|0/0|0/0|5/5
Blank |0/0|0/0|0/0|0/0|5/5

One clean B contained a spurious dollar sign and was refused. Another clean A became 195.2. Occlusion produced syntactically valid wrong numbers. The unit check succeeded even when recognition was exact. Binary improved some clean and sign cases and lost Duplex readings. Keep the primary gate unchanged. Neither route is reliable enough for unattended measurement. The numerical interval cannot account for a missing digit.

## M4.2 | Causal interventions

In each group the typed route answered Yes for base, equivalent wording and irrelevant change. It answered No for target switch, threshold change, lower B and shuffled values. Missing image, missing instruction, conflicting labels, incompatible unit and missing target all produced refusal. Fixed, typed, retry and privileged tokens each had zero final loss over 60 grouped cases. The missing-input controls refused everything, loss 35 each. The constant-Yes arm lost 400 (it also receives the shared missing-image guard). Those controls test essential inputs and a constant shortcut. They do not estimate the strongest possible unimodal predictors.

**Endpoint agreement concealed a wrong observation.** Group 42201 supplied 33.6 C. The engine reported 35.6 C at OCR score 82. Both values lie above 25 and below 45. This persisted in five paired variants, including the A-target intervention where B is a protected secondary reading. The typed, fixed and retry arms passed 30 of 35 answerable intermediate checks. The privileged route passed 35. The gate checks parsed target and exact B, not every intermediate field. All correct final decisions therefore leave the multimodal pilot inconclusive. The structured parser and same OCR were shared across arms. No language model or direct vision-language comparison was measured.

## M4.3 | Interoperability and economics

Twenty panels, two questions each. Totals in ms across all groups. The last two columns give explicit grayscale bytes handed to the OCR wrapper and total elapsed ms divided by correct answers.

Arm | Total ms | Planner ms | Correct | Bytes | ms/correct
---|---:|---:|---:|---:|---:
Repeat both rows |338.944|0.422|37|8000000|9.16
Shared tokens |164.552|0.283|37|4000000|4.45
Shared plus cached task |162.326|0.213|37|4000000|4.39
Row only |164.269|0.274|37|4000000|4.44

Repeated/shared paired ms were 66.14/32.35, 68.17/33.38, 66.67/32.35, 69.21/33.13 and 68.75/33.35. Sharing saved 51.45% of elapsed time with identical decisions for both tasks. Three refusals persisted. Shared full-size Simplex and Duplex took 48.71 and 48.27 ms. Their half-size variants took 33.09 and 34.48. All three refusals occurred at half resolution. Equal dimensions with another encoder or revision failed compatibility. Box conversion round-tripped on these integer half-frame boxes.

The cached arm prewarms A outside the timer and hits once per panel. Small differences versus direct sharing cannot establish a cache advantage. ROI uses known row order and can miss contradictions elsewhere. No model retraining, novel feature-space transfer or general detection result follows. This gate concerns structured reuse in one frozen backend.

## M4.4 | Bounded replay

Service simulation per seed with 120 arrivals at 30 Hz and a final drain

Service | Served | Superseded
---|---:|---:
5 Hz |21|99
15 Hz |61|59
30 Hz |120|0
Adaptive schedule |46|74

Every served sequence remained ordered. The newest item survived. Wrong ID, stale timestamp and obsolete generation checks refused publication. Adaptive here means a scheduled pressure change. It is not a learned controller.

Separately, all 60 MJPG decisions agreed on alternating high and low readings. The serial loops took 0.67694 s total including video opening and closing, 88.6 frames/s or 11.28 ms per correct decision. These are five short generated clips. They neither establish sustained webcam FPS nor measure presentation latency. Median cold engine setup including verification and starting the Rust worker was 22.46 ms, range 22.03-28.71, excluding interpreter and import startup.

Observed nearest-rank milliseconds across 60 frames

Scope | p50 | p95 | p99
---|---:|---:|---:
Acquisition through result |10.7264|12.0684|12.6160
Read and RGB conversion |0.6415|1.3759|1.5251
Grayscale preprocessing |0.0991|0.1650|0.2018
Copy and set image |0.1098|0.2659|0.3179
OCR |9.4680|10.0086|10.1113
Rust planning |0.0118|0.0332|0.0374
Rust reasoning |0.0028|0.0104|0.0116
Plan and join round trips |0.2900|0.4973|0.6299

Round trips include Rust work. End to end excludes display, application queues and final JSON printing. Each 800 by 400 RGB buffer contains 960000 bytes. OCR received 320000 grayscale bytes per frame. Median process resident snapshots were 70.96 MB for the host and 4.41 MB for Rust. Host median peak working set was 75.51 MB. A separate tracemalloc pass on twenty warm synthetic requests with plan reuse observed 486798 bytes peak traced allocation and 3666 live bytes at the end. This excludes native allocation pools. There were no GPU transfers in the CPU path. Per-process GPU memory and energy were not measured.

## Reproduction and repository verification

Windows NT 10.0.26300, Intel Core Ultra 9 275HX, NVIDIA GeForce RTX 5080 Laptop GPU 16303 MiB driver 616.87, CPU OpenCV 4.12.0 with zero reported CUDA devices, Tesseract 5.5.4 via tesserocr 2.13.0, CPython 3.12.16, Rust 1.100.1 release x86_64-pc-windows-msvc. No controlled affinity, power state or energy meter. See [setup and commands](m4.md). Run from the repository root. The separate historical Python suite needs its NumPy-enabled interpreter.

```powershell
cargo fmt --check
cargo clippy --all-targets -- -D warnings
cargo test --all-targets
cargo build --release
python -m unittest discover -s experiments
target/m4-env/Scripts/python.exe -m unittest discover -s perception
target/m4-env/Scripts/python.exe perception/smoke.py
target/m4-env/Scripts/python.exe -m pip check
$ami = 'target/release/ami.exe'
& $ami list
& $ami plan fixtures/converted.json
& $ami run fixtures/converted.json
& $ami run fixtures/frame-mismatch.json
& $ami bench --iterations 100000
foreach ($n in 0..4) {
    foreach ($op in 'run','status','resume','report') {
        & $ami experiment $op "m4.$n"
    }
}
& $ami vision verify
```

Passed 80 Rust, 39 historical Python and six perception tests. A withdrawn desktop window exercised synthetic start, inspect, stop and close with enumeration mocked. CLI image, folder, replay and video paths ran separately. Ruff 0.12.10 format and lint checks passed. The intentional frame mismatch returned status 1. M1 benchmark medians across 20 batches in ns/pair were 224.456 inline, 246.475 reused, 267.951 planned with construction and 7.267, 88.223, 101.440 preconstructed.

The controller uses the existing exclusive measurement lock and keyed compressed checkpoints under target/experiments. Resume computes missing seeds with matching fingerprints. Use a fresh run after source changes. Verify starts one fresh process per seed and excludes timing and memory from equality. These are same-host deterministic replays. They cannot substitute for independent physical groups.
