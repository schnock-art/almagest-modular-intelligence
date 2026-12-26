# E4 | Where would AMI invest?

**Prefer targeted trials. Proceed to A3 with fixed and simple timing controls.** A blind rule located the largest separable cost in 9 of 10 resolved conditions. The last timing alone did equally well. In the file-based panel job the rule could not identify a unique winner, yet switching transport was a good investment. On a changing mix the selector was confidently wrong. Nothing was deployed.

[Protocol](e4-protocol.md) at 1fa6c73, implementation freeze 8d25bd2, [first timing run](e4-first.csv) at 2efca68, [complete replication](e4-measurements.csv) at 2a93dc5. The original base was 11294d2. The first warm-up needed a directory creation fix. Run 1 completed all timing blocks but hit the 500-job minimum-duration guard in the physical supplement. The specific fast cell was not logged. Only the cap changed to 5000 for run 2. Both decision checkpoints precede evaluation. The audit re-created the recommendations from calibration alone and checked the measured costs. Run 2 raw SHA256 was 0c4132e00c6f40aa49c09f00d3fb15d7e95e72891f7667c028472c30c7fe9b8d.

## What was independent?

An authored algorithm received opaque shuffled keys, three samples per key, frequencies, protected eligibility, measured trial timings and a horizon. No pixels, workload IDs, semantic priorities or evaluator answers. It selected from authored alternatives. No learned estimator, invention of interventions or unrestricted modification. Ordering and identities are hidden, timing signatures and frequencies remain observable. Renaming, reversed order, sparse data, overlap and a contaminated winner are tested in test_e4.py. No claim of resistance to adversarial telemetry.

Each job is serial. A stage is a blocking request, including worker setup for the request, wire costs and local checks. A1.1 batches include their fixture setup. Vector, graph, discovery and historical binding stages are independent requests in a queue. Their totals are not a decomposition of a single mathematical call. Only the visual chain passes evidence between stages. Its mixed version adds independent graph requests. OCR children are contained in extraction. Process CPU can overlap, so wall measurements never add CPU or nested durations to enclosing time.

Seven held-out uninstrumented whole-job measurements were paired with separate leave-one-stage-out controls. Missing outputs were replaced with the corresponding frozen synthetic inputs. Such controls skip real checks and are never executable alternatives. Attribution is marginal, need not sum to one and may include cache, IPC and scheduling effects. The reference uses the top median fractional removal with >=45% share and >=15 point lead. Timing blocks were held out, fixtures and operating regimes mostly familiar. There was no physical generalisation test.

## Localisation

Run 2. Share is calibration median, base is held-out median ms per entire job. A dash means abstention or unresolved. Numbers of requests and widths are frozen in [the job definitions](../experiments/e4_jobs.py).

| Job | Base ms | Top share | Call | Removal reference |
|---|---:|---:|---|---|
| tiny | 14.80 | 81.5% | fresh | fresh |
| dense | 30.50 | 81.5% | fresh | fresh |
| copies | 45.11 | 89.5% | convert | convert |
| small-index | 12.12 | 50.4% | - | - |
| large-index | 33.31 | 65.7% | candidates | candidates |
| history | 26.21 | 76.4% | execute | execute |
| balanced | 22.79 | 34.5% | - | - |
| routes | 19.26 | 89.1% | capacity | capacity |
| algebra | 18.33 | 63.7% | integral | integral |
| shift | 22.98 | 93.3% | fresh | candidates |
| panel | 18.75 | 49.6% | - | - |
| boundary | 10.72 | 86.6% | extract | extract |
| mixed | 40.72 | 73.0% | capacity | capacity |

H1 cleared in both runs. All 10 resolved cases received calls, 9 correct. All three unresolved cases received abstentions. Random scored 1/10. Last exclusive, frequency times median unit cost, E2 first-value cache semantics and analytical half-cost ranking all scored 9/10. The cache control reproduces the simple rule, without the E2 scheduling engine. With fixed counts and similar totals these baselines are strongly related. No advantage over simple timing is established. The history job spent 76% on 400,000 cheap executions even with more expensive binding operations present. Moving from 22 to 98 entries made typed enumeration dominant at the same frequencies.

Mean reciprocal rank of the predicted top in the removal ranking was 0.962 across 13, including unresolved. Brier score of the top's three-sample win frequency against first place was 0.0855. This is a descriptive stability score. Unanimity missed the shift. Ranking never saw held-out counts change from 70,000 fresh and 5,000 scans to 1,000 fresh and 130,000 scans. Recheck descriptors before trusting a profile. Median absolute half-cost sensitivity error was 0.31 percentage points versus half the removal contrast. Amdahl gives 1/(1-share/2) for ideal serial halving. No kernel was assumed physically twice as fast.

## Interventions

H2 median absolute prediction error over 16 substantive alternatives was 1.43 points in run 1 and 0.87 in run 2, below 10. Predictions are median paired calibration savings. This is forecasting repeated trials, not zero-shot cost prediction. H3 results at 100 additional identical jobs follow. Payback is first integer above total measured calibration and reasoning cost divided by median paired absolute saving. Net is projected from measured differences. Ranges are min to max across seven blocks.

| Frozen choice | Forecast | Observed saving | Predicted / observed payback | Net ms | Decision |
|---|---:|---:|---:|---:|---|
| tiny hand | 73.4% | 74.1% [71.8,74.9] | 17 / 17 | 913 | retain |
| dense reuse | 68.0% | 67.6% [64.2,70.1] | 20 / 20 | 1636 | retain |
| routes cached plan | 17.9% | 18.8% [17.2,22.5] | 67 / 63 | 136 | retain |
| panel persistent | 46.7% | 43.1% [42.4,45.1] | 32 / 37 | 510 | retain |
| shift hand | 83.4% | 1.2% [0.6,2.7] | 14 / 644 | -144 | reject |

All five won 7/7 on raw wall time. The first four cleared all gates in both runs. Regret relative to the best eligible measured median including no change and the neutral repeat was median zero, worst about 3.2 points. Corruption (dropped request or stale provenance) failed every block. Repeated baseline median differences spanned -9.87 to +0.44 points. The copies condition is noisy. Monitoring added a median 0.35% across cases versus -0.06% on run 1. No precise small overhead claim.

The selector took 20 to 82 microseconds per scenario including masking. Trial work dominates. Across all 13 searches including failures, sum of median savings less calibration and diagnosis at 1, 100 and 1000 future jobs each was -4171, +107 and +38998 ms. Run 1 also gave +108 ms at 100. Applying each held-out block separately gives -1 to +252 ms at 100 in run 2. Shared startup including engine, worker and three reference frames added 66.6 ms once. Charging all of it leaves about 40 ms at 100, before maintenance. Repeating calibration once would erase the gain. No measured long-term maintenance rate. These projections exclude experimental oracle runs, outer metering, report generation and human development. They compare a frozen choice with no search, not a deployed online optimiser. The CSV includes arm-specific costs, win counts, paybacks and projections.

## Physical measurements

Windows 11 build 26300, Balanced, Intel Core Ultra 9 275HX, 24 cores / 24 threads, 33,738,096,640 bytes visible RAM. Temperature, throttling and AC state unavailable. Rust 1.100.1 release, binary64 vector work, checked A1.1 exact rational paths, Python 3.12, pinned M4 English OCR with learning disabled, uint8 RGB, OpenCV 4.12.0.88, NumPy 2.2.6 and tesserocr 2.13.0. Three independently shuffled windows of at least 120 ms. Gross RAPL_Package0_PKG, no idle subtraction, no process isolation. Windows process CPU covers Python and persistent Rust worker, excludes spawned file client and idle vision core. Peak working sets are lifetime high-water marks, about 79.3 and 5.4 MB respectively. No whole-system memory or process-specific energy claim.

| Matched job | Batch ms/job | CPU ms/job | Jobs/s | Package J/checked job |
|---|---:|---:|---:|---:|
| tiny fresh | 14.84 | 15.63 | 67 | 0.423 |
| tiny validated hand | 3.85 | 3.91 | 260 | 0.099 |
| dense fresh | 32.50 | 31.25 | 31 | 0.814 |
| dense validated hand | 26.21 | 25.00 | 38 | 0.659 |
| dense reuse | 10.34 | 9.94 | 97 | 0.249 |
| panel file | 18.69 | 11.16 partial | 54 | 0.599 |
| panel persistent | 10.54 | 10.42 | 95 | 0.307 |
| panel fixed pipe | 10.49 | 10.42 | 95 | 0.283 |

A job succeeds if all its requests meet the registered contracts, including a required unknown. Raw nalgebra kernel batches alone took 0.154 and 1.867 ms for 60,000 tiny and 25,000 dense dots including worker call. They omit other queue work and full checks. The validated handwritten alternative only supports this vector fixture family. Reuse amortises immutable validation. Separate A1.1 allocation probes over 100 dense calls found 100 allocations / 22,400 B fresh vs one / 224 B reused, zero for hand. Conversion allocated 800 times / 1,672,000 B including 1,638,400 B vector payload. No full Python heap attribution.

Panel acquisition including synthetic rendering and digest was 1.06 ms, extraction 9.27 ms (8.96 OCR, 0.12 preprocessing, 0.21 copy, 320,000 gray bytes), file bridge 8.08 ms and independent Decimal verification 0.051 ms. Persistent boundary extraction dominated with 9.32 ms against a 0.27 ms bridge. Mixed graph work reached 29.84 ms. The conclusion depends on the workload. The file-to-pipe change bundles process lifetime, serialization and transport. No attribution to one of these alone.

## Reacquisition

Each policy evaluated six controlled scenarios per block. The target is the latest display, including one explicit transition. Policies may observe prior decisions, a change signal and common-source identity. They never see the target. A repeated source stays one observation for inference even when billed twice. A contradictory fresh reading without a change signal yields unknown. The cost rule uses calibrated boundary latency and a 15 ms cap. The cap did not bind here. This tests redundancy filtering more than marginal cost sensitivity.

| Policy | Looks | Correct | Wrong | Unknown | ms/six | Gross J/correct |
|---|---:|---:|---:|---:|---:|---:|
| single | 6 | 1 | 4 | 1 | 63.1 | 2.12 |
| always | 12 | 3 | 1 | 2 | 126.5 | 1.33 |
| confidence | 10 | 3 | 2 | 1 | 105.4 | 0.93 |
| consistency | 10 | 2 | 1 | 3 | 104.5 | 1.83 |
| budget | 11 | 3 | 1 | 2 | 116.1 | 1.08 |

M4 read 15.1 as 195.1 on a 31.0 companion display. Its confidence passed the threshold. An independent conflicting look produced abstention. Repeated identical pixels preserved the error. The budget rule matched always on quality while skipping one duplicate. Confidence spent fewer joules per correct answer but doubled wrong answers. These deliberately adverse fixtures include the smoke-discovered failure. No prevalence or general safety claim.

## Offline supplement

[Separate registration](e4-model-protocol.md) after the primary analysis. Installed Gemma 3 4B GGUF Q4_K Medium (model layer aeda25e63ebd698fab8638ffb778e68bed908b960d39d0becc650fa981609d25), zero reported VRAM, six threads requested. The initial 60 s warm-up timed out. The restarted five-minute budget allowed warm-up and only two complete shuffled pairs before censoring the third. No scored request was retried. Both transcribed (19,18) and (21,32) correctly. Model wall times 88.70 and 88.85 s, CPU 88.72 and 88.80 s, gross package 2551 and 2566 J, runner peak 4.07 GB. M4 wall times 10.64 and 9.62 ms, CPU ticks 15.625 ms each and gross 0.431 and 0.118 J. Very short counter windows are unreliable. The model did not implement the A2 receipt. This incomplete transcription comparison cannot rank general accuracy. No external models, fees or camera.

## Reproduction and checks

Provision the [M4 environment](m4.md), build all release binaries on Windows and use an unused run number. The CLI uses AMI_PYTHON if set. Repeating run with identical sources resumes checkpoints. Inspect and invest require local records. Published aggregate CSV files omit private data. Baseline and batch times are ns/job, fractions are dimensionless, empty means unavailable or inapplicable. The historical audit switch is specific to the original two local runs.

~~~powershell
cargo build --release
target/release/ami e4 run 3
target/release/ami e4 review 3
target/release/ami e4 invest 3
target/release/ami e4 inspect 3 shift
target/release/ami e4 inspect 3 looks
target/m4-env/Scripts/python.exe experiments/e4_audit.py 3
~~~

On this workstation ran run 1 and 2, review 2, invest 2, inspect 2 boundary and looks, audit 2 --historical, and the optional experiments/e4_local.py (requires installed local Ollama and model, partial results under target). Verified cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (102), cargo build --release, target/m4-env/Scripts/python.exe -m unittest discover -s perception (8), experiments/a2_audit.py 1 under that interpreter (162), uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments (54). Release ami list, plan and run fixtures/converted.json, run on frame-mismatch and time-mismatch with expected refusals, bench --iterations 100000 (6.54/82.16/92.27 ns inline/reused/replanned preconstructed). No historical campaigns repeated.

For A3 hold out domains and mappings as well as blocks. Include cheap descriptor drift detection as a control. Measure the price of a failed search and preserve abstention on conflicting evidence. Defer M5/M6, deployment, open-ended acquisition and self-modification.
