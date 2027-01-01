# L5B.1 | Linguistic generalisation and consequences

**Study completed.** See [Round 033](round033.md). The opening and launch instructions below are historical. Use Analyze for saved results and preserve the opened panel.

[Standard review](round032.md) · [Round 033 lock](rose-protocol.md)
· [Operator](../scripts/rose.ps1) · [Examiner](../experiments/rose_run.py)

## Retrospective review, 1 January 2027

Codex engineering review at b22a9f7 with original Standard and Comprehensive
weights. Verified all recorded source and model digests, training data
regeneration, selection, seed and epoch metadata. Replayed predictions
twice. Standard matched the original typed and direct predictions on both
observations. The original Standard opening remains in place. Same samples
and seeds, 576 seed-requests per column, three measurements of each of
192 requests. No new training or new protected evidence for this comparison.

|Measure|Standard familiar|Comprehensive familiar|Standard exposed|Comprehensive exposed|
|---|---:|---:|---:|---:|
|Exact|576|576|369|359|
|Typed verified on both observations|576|576|364|350|
|Direct answers on both|173|141|130|122|
|Exact with original typo|576|574|365|316|
|Median composite ms|0.2943|0.2902|0.3701|0.3606|

**Round 033 F01 is 359/576 = 62.3264%**, retrospective. Across seeds
119, 120, 120 versus 122, 124, 123. The checkpoint difference is −1.7361
points. All 217 Comprehensive errors concern operation. No original
target, direction or anchor errors. Typo loss was 43/576 versus 4/576.
Composite latency includes paired typed and direct predictions, typed
execution checks and a corrupted request. Do not compare to Round 032 F11.

The original development rule chose different capacities and epochs.
Standard saw 1,056 examples six times, Comprehensive saw 10,080 once.
Comprehensive used 409 buckets versus 40,960 and recovered neither the
clean nor corrupted lead. This cannot isolate volume. F02–F12 await
the single joint opening. The controlled volume arm keeps width, epochs
and templates fixed, but naturally changes the number of updates.

## Interfaces and experimental limits

|Route|Available evidence and limits|
|---|---|
|Legacy L5|Hashed features and ordered colours, fixed catalogue, L1 plan and B1 execution. An observation can change a linguistic prediction.|
|New character comparison|Same classifier, controlled deletion or doubling versus unchanged requests. Test-only spelling, case and spacing probes preserve role words. No correction authority.|
|Bilinear direct|256 hashed text buckets crossed with 17 or 81 scene features. Every possible target/anchor/direction count is supplied, with zero indicators and optional bins. Answer labels only. 104,448 or 497,664 coefficients versus 98,304 full typed. This is a strong relational prior. No matched-cost conclusion.|
|Flat and factorised|Same 18 training intentions and omitted six combinations. Nine slot logits versus 24 class logits per feature. The flat model has no positive examples for omitted labels, an intentional disadvantage. No expansion beyond the 24 supported goals.|
|Consequence investigation|Offline typed flower subsets, identity, quantity, prohibition, protected indices and persistence. Uses supplied alternative coverage and bounded worlds. A separate raw-text rule generator can miss a reading. No adoption of L4B receipts, L4C recovery, L4D authority, M6/R5 transfer or operational retention.|

The garden census crosses two colours, four starting counts, four changed
locations, three purposes and six contrasts plus missing-candidate and
no-observation controls. There are 640 trials with repeated structures.
An independent set oracle judges required action from typed alternatives.
Immediate, structural, critical-word, similarity threshold, counterfactual
and always-clarify comparators are recorded. Nearest commits whenever
a world exists. On unresolved material pairs this is an error by definition.
F07 therefore measures prevention of unilateral commitment. It cannot
establish recovery of human intent. F06–F08 are controlled checks with
supplied alternatives. Always inspect candidate recovery and service too.
No persistent prohibition is represented as selecting its complement.

Fresh panels use the known training wording on the same observation as
the new wording. Size changes draw separate layouts within block. The
wording effect is paired within scene. The size effect averages over
new layouts. Repeated colour orders can recur by chance. The overlap
check covers normalised exact and >=0.85 trigram Jaccard against historical,
development and mock language. No independent authors or blind-to-code
families. New exposure retires this generator for independent L5C tests.

## Run from repository root

Existing Windows M4 Python 3.12.16, NumPy 2.2.6 and local O1 renderer.
Keep both original L5 profiles at their existing root. Source byte changes
including line endings can invalidate provenance. Use this same checkout.
Do not run the original Comprehensive Evaluate command.

```powershell
$run = '.\scripts\rose.ps1'
& $run Review
& $run Smoke
& $run Gallery
Start-Process "$env:LOCALAPPDATA\Almagest\L5B1-1\Smoke\garden.html"
```

The Study regression has already run on the engineering host. Repeating
it rereads sealed outputs and checks replay. For unattended execution
the operator can run the following in a standalone terminal with Codex closed.

```powershell
& .\scripts\rose.ps1 Resume -Profile Study
```

That command includes the fresh examination. For a manual checkpoint
before opening, run the following two blocks instead.

```powershell
$run = '.\scripts\rose.ps1'
foreach ($mode in 'Preflight','Regression','Generate','Verify','Develop','Screen','Train','Status') {
  & $run -Mode $mode -Profile Study
}
```

Develop fits the direct candidates. Screen completes all fits, selects
by paired development accuracy and records the choice. Train seals the
same fits. Evaluate checks the freeze before writing its own opening.

```powershell
foreach ($mode in 'Evaluate','Audit','Analyze') {
  & $run -Mode $mode -Profile Study
}
```

Use the same Resume command after interruption. Single-writer lock,
atomic records and model/seed checkpoints. Unfinished units restart.
Do not change roots or remove seals to solve a mismatch. Preserve failures,
check original source bytes and restore only intact private backups.
These local checks detect drift, without authenticating malicious edits.
Keep terminal logs private. The runner never writes into L5/1.

For subsequent offline review run Analyze again. Use the compact
`summary` under `$env:LOCALAPPDATA\Almagest\L5B1-1\Study`. The data field
has signed endpoints, H1–H5 decisions, intervals, per-frame and seed rates,
garden confusion counts and timings. Arm arrays give immediate correctness
and paired service percentages. Count arrays give successes and totals.
Model records include development pruning and whitespace sensitivity.
Compare coverage and condition on matched ranges. Record negative findings,
any deviations and actual rights before releasing aggregates. Do not
send raw responses, model files or scene identifiers.

## Engineering measurements and release boundary

Smoke 2.06 seconds and 5,887,484 bytes including the gallery on Windows 11,
Intel64 Family 6 Model 198. One requested CPU numerical thread, zero GPU
and VRAM. Plan 1 GiB RAM, 512 MiB free storage and 1–4 minutes for Study
based on Smoke train and paired replay rates. Time and RAM are estimates,
not enforced limits. Wall times exclude startup except the Smoke total.
Energy, peak RSS and physical core affinity unavailable. Timing ratios
are descriptive. Active counts, collisions, magnitude and random deletion
are diagnostics. On 96 development rows Smoke full got 26 exact, removing
the highest half of active coefficients left 7, lowest half 29, random
half 21. No pruning of confirmatory fits. Both direct arms tied at 20/96
paired development service. No quality-equivalent cost claim.

[Original register](rose-protocol.md) reconciled for engineering. Used
only local AMI synthetic material, existing weights, NumPy and the
trusted L4A/O1 gallery stack. No external corpus, teacher, user content
or transfer. Scripted Exhibition XXVIII uses separately authored cases
and raster centre checks. Code, prose and inspected original aggregate
results follow project terms. Private derivatives remain outside Git.

Verification included cargo fmt --check, cargo clippy --all-targets
-- -D warnings, cargo test --all-targets, cargo build --release, Ruff,
M4 unittest discovery for test_rose.py, original Standard audit, B3.2
Smoke audit, replay of both historical checkpoints, Smoke, Resume and
gallery controls in a mock DOM. No new protected evaluation in engineering.
