# Wort/1 · The first Schnockel

[Registration](wort-protocol.md) · [Prior evidence](round034.md) ·
[Interpreter](../experiments/wort.py) · [Independent reduction](../experiments/wort_audit.py)

**[Round 035 completed and reviewed](round035.md).** Both panels are retired. The launch sequence below records the original procedure. Use the read-only reduction in the review for verification.

Engineering review, 2 January 2027, before Study. The narrow question
is whether knowing which participant occupies a slot helps more than
a conventional parser with access to the same words. A second question
is whether a definition can change a preview without a weight update.

## Operator

From the repository root in Windows PowerShell, use the existing M4
environment and the original LocalAppData Almagest/L5C-1/Study store.
No network or additional packages. Close Codex before the Study command.

```powershell
.\scripts\wort.ps1 Preflight -Profile Study
.\scripts\wort.ps1 Study
```

Study includes Develop, Train, Freeze, Evaluate, deterministic replay,
audit and summary generation. Each stage can also be called by name
with -Profile Study. Evaluate opens both panels. Leave the window open
until completion. Allow roughly 10–60 seconds on this machine, 1 GiB RAM
and 512 MiB free disk. Estimates extrapolate from one seed and panel.
The inherited writer checks a ten-minute invocation limit at saves.
The default private path is $env:LOCALAPPDATA\Almagest\Wort-1\Study.
A single writer holds the lock. After exit use the following as needed.

```powershell
.\scripts\wort.ps1 Status -Profile Study
.\scripts\wort.ps1 Resume -Profile Study
.\scripts\wort.ps1 Replay -Profile Study
.\scripts\wort.ps1 Audit -Profile Study
.\scripts\wort.ps1 Analyze -Profile Study
```

Resume can open Study if it has not yet begun. Reuse identical files,
environment and weights. Completed per-seed and per-panel files are
hashed and reused, unfinished units regenerate. No overwrite on drift.
Never move to a new root to count an opened panel as fresh. Preserve
partial runs. Local hashes detect drift, they provide no authentication.

Analyze verifies the audit and recomputes from stored predictions.
Read protectedsummary and confirmationsummary separately. Record manifest
pin, selection, signed F01–12 with F04 labelled proxy, family intervals,
gates and misses. Compare conditional errors to withholding rates,
agreement to exact roles, and latency to quality. Report F07 unavailable
if its service check fails. Keep paired scenes and seeded repeats grouped.
Review source rights and retire opened material before releasing aggregates.
See the [forecast ledger](round035.md). No promotion or automatic follow-up.

## Exhibition XXX and verification

```powershell
.\scripts\wort.ps1 Gallery
Start-Process .\target\wort-gallery.html
.\scripts\wort.ps1 Smoke
.\scripts\wort.ps1 Audit
.\scripts\wort.ps1 Analyze
.\target\m4-env\Scripts\python.exe -m unittest discover -s experiments -p test_wort.py
.\target\m4-env\Scripts\python.exe -m unittest discover -s experiments -p test_iris.py
.\target\m4-env\Scripts\python.exe experiments/audit_round034.py
```

Expand each reading to inspect spans, subject and reference edges, scores
and plans. The button reveals a precomputed lesson. A second in-memory
ledger checks the sentence independently and answers after the teacher
is discarded. Geometry is checked before drawing. The display is scripted,
with no live input, pixel readback or transfer of a K grant.

## Census and implementation choices

|Existing mechanism|Boundary in this experiment|
|---|---|
|L1–4, L5A/B and [Iris](iris.md)|Reuse language.goal, evidence, solve, scene schema and sorted-coordinate oracle. Retain expressed and canonical direction. Frozen character heads provide direct, slot, literal-cue and learned role controls. No imported evaluator labels.|
|A1 numerical and graph ports, A2–4.5 correspondence|A1 network, M6 lifetime and R5.1 already use petgraph. Keep a Python adjacency index here because the existing learning and solving path is Python. The tiny local fan-out needs no database. Reuse iris_world.inverse for declared pairs only. Full A4 matching and Rust integration remain open.|
|M3 composition, M6 repair and R5/R5.1 retention|Source IDs, versioned definitions and append-only restoration are local analogues. No compiled cache reuse, dependency propagation or operational retention. Missing, unknown, false and disputed observations remain distinct.|
|F1–4 and O1|Use constrained radial geometry and check count, colour, petal spacing and reference clearance. No transfer of gallery observations or trained visual evidence.|
|K1–3 and S|A concept points to a possible procedure. A peer can parse evidence locally. Compatibility, classroom transmission and real authority checks stay outside this sandbox.|
|I1–5, B2–3.2 and E|Use paired fresh scenes for consequences, local checkpoints and batch-one elapsed timing. No acquisition planner, historical test reuse, remote author, energy readings or live service cost inference.|

The English index has form keys, lemmas, plural aliases, category, sense,
construction class, evidence and unrated confidence. A typed sentence
stores token offsets and candidate edges. Authored rules use number,
pronouns, fronting and possession to bind a target and landmark.
Unsupported senses remain inspectable. The catalogue separates colour
palettes by role, so the span ablation also tests type rejection.
Matching surface colours alone could be a shortcut. The learned cue
table uses development frequencies. No learned lexical model was fitted.
The supplied previews use a separate flower grammar and integer arithmetic.
The definition reader accepts one English form. A plain substitution
control has the same properties. Seven templates include a refusal.
One must distinguish getting a new name from discovering a new concept.

## Engineering evidence only

On Windows Intel64 family 6 model 198, one numerical thread, M4 NumPy
2.2.6, frozen seed 51, final Smoke took 1.82 s including replay, peak
66.1 MB and 1.78 MB stored. Startup 271 ms. Development grammar and
graph tied at 576/576. Full Smoke grammar got 768/768, graph 672/768
and slot 320/768. The graph rejected 96 occurrences of “near here”.
All 384 inverse rows were exact for both grammar and graph. This misses
the improvement gate. The table exercises reporting only.

|Measure|Disposable Smoke|
|---|---:|
|F01 inverse exact|100%|
|F02 vs grammar|+0 pp|
|F03 span difference|+75 pp|
|F04 independent|Unavailable (procedural 87.5%)|
|F05 held vs slot|+45.83 pp|
|F06 full set at four|96/96|
|F07 fewer scores|97.92% (192 vs 9216)|
|F08 wrong previews|0/384, zero commitments|
|F09 verified supplied|14/14|
|F10 natural minus supplied|0 pp|
|F11 median vs slot|0.1904×|
|F12 median at 100×|0.9794×|

All 96 unique controls served. Eight disjunctions matched answers then
diverged. Dictionary substitution also got 14/14, absent 0/14. Graph
median 9.7 µs vs linear grammar 3.1 and slot 50.95. Expanding inert
keys raised serialized index size from 5,142 to 439,392 bytes and p95
from 11.41 to 17.50 µs. Only the first 96 rows were timed in fixed order.
Storage and startup in the timing table refer to index construction only,
excluding model arrays. No scaling law or service advantage follows.

Preserve disposable pilots under temporary Wort-pilot35 roots. Initial
uppercase names failed validation. A later pilot exposed reversed labels
in development and Smoke, order-sensitive set comparison and missed
blue contradiction. Corrected before opening. The near-here failure
remains. Rust fmt, Clippy with warnings denied, all-target tests and
release build passed. Nine new and four Iris tests passed, as did the
Round 034 reduction, gallery generation, Smoke, Replay, Audit, Resume
and Analyze. No full historical campaign reruns.

## Limits and next experiments

No independently authored challenge, NLP packages (spaCy and NLTK absent
in M4), general dependency parser, learned sense ranking, nested scope,
symmetric or conditional relation study, neural retraining or independent
human evidence. The challenge source is visible to its author. Repeated
risk patterns and flower tasks are controlled probes, with shared grammar
across panels. The prefix diagnostic reuses tokens and narrows two
readings without executing. Measure genuine incremental role revision,
balanced overlapping colours, depth, capability count and learned
retrieval separately. Investigate A4 correspondence with counterexamples,
R invalidation and K/S local admission in full L-G4.

Actual engineering inputs match the [registration](wort-protocol.md).
Codex-authored synthetic fixtures, the supplied definition, unchanged
local L5C/1 reader and installed NumPy under existing notices. No new
external influence, dependency, data, publication or onward teaching.
Keep raw evidence private. Only original inspected aggregates qualify
for later release under project terms.
