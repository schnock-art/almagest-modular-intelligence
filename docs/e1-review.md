# E1 | Measure the observer

**Run a narrow E2.** Full per-call observation exceeded the preregistered 5% threshold on four tasks. Sampling every sixteenth task still exceeded it on three. This establishes an opportunity to avoid work. It does not establish that a predictor pays for itself. Leave defaults alone, allow A1 alongside this comparison and defer E3.

[Primary registration](e1-protocol.md) at 3f4d4d7 and [later energy registration](e1-energy-protocol.md) at 6f7c2d4. [Timing summaries](e1-measurements.csv) and [package summaries](e1-energy.csv) include every arm. These are separate runs. The primary records have null energy.

## Wall cost per correct success

All timed tasks succeeded. Each row compares identical checked work over 24 blocks. D calls directly. M dispatches through one queued callable. R repeats M. S observes 6.25% and F observes 100% of calls including JSON encoding to memory. D/M/R observe 0% inside tasks. Brackets give paired percent median intervals by ranks 7 and 18. Percentages compare against M except dispatch against D.

| Task | M ns | Dispatch % | S % [interval] | F % [interval] |
|---|---:|---:|---:|---:|
| Scalar | 0.805 | 13.8 | 2091 [1997,2109] | 33514 [32039,34057] |
| 16 doubles | 6.29 | 18.7 | 273 [267,275] | 4289 [4116,4403] |
| 1024 | 580 | 0.36 | 2.90 [2.49,3.08] | 48.4 [47,50.6] |
| 65536 | 39164 | -0.38 | 1.20 [-0.21,5.94] | 0.01 [-0.93,1.82] |
| M1 converted | 57.5 | 0.44 | 29.4 [27.8,30.2] | 474 [467,479] |
| M4 OCR | 9.31 million | -0.15 | -0.57 [-1.53,1.02] | -0.34 [-1.54,0.60] |

All R intervals include zero. Dispatch clears the gate only for scalar and 16. S at 65536 is unresolved even though F is small. Retain that awkward result. The S median fell from 2.71% to 0.84% across halves and was 0.086% in longer supplementary windows. These are sensitivities, not replacement gates. H1 and H2 hold in this sample. H3 is partly supported. Interleaving balances order in expectation. Serial dependence, frequency changes and shared caches can weaken nominal interval coverage. One workstation, no affinity pinning or familywise inference.

The timing CSV gives median ns, reciprocal successes/s, pooled process CPU ns/task, median encoded bytes/task and post-batch RSS extrema in bytes. Further fields give paired absolute difference, percent median, ranks, half-block medians and decision. D is its own reference. Probe rows compare with noop. For example M1 fell from 17.4 million successes/s to 3.02 million under F. CPU reads advanced in 15.625 ms steps. Zero and erratic short-batch CPU values are below reliable resolution. OCR pooled M/F CPU was 9.32/9.20 ms per success. No CPU savings claim.

## Attribution and limits

Median incremental Rust probe ns per iteration over an opaque loop were 21.2 for Instant, 99.7 for GetProcessTimes, 249.9 for the enclosing two clock and two counter reads, 22.7 for a timestamped provenance tuple, 20.4 for reserving and freeing 8192 bytes, 40.5 for a hot 8192-byte copy, 11.7 for encoding a fixed JSON tuple and 185 for checking 1024 finite doubles. The quota predicate alone was indistinguishable from loop overhead. This excludes branch consequences. Even charging the whole boundary to a 200000-call scalar batch gives about 0.00125 ns/task. Enclosing CPU calls sit outside wall timing. RSS reads and controller I/O sit outside both. The boundary probe covers Rust only.

F adds roughly 269-279 ns across the first three numerical tasks and M1. Two process reads alone plausibly account for most of that. Probe costs cannot simply be summed because compiler, data and cache contexts differ. Logging here overwrites a buffer. It excludes persistent writes and backpressure. Rust reserves one 128-byte log buffer per batch outside wall time in all arms. Python encodes new bytes per event. Process RSS ranged from 4.36 to 5.10 MiB for Rust and 65.08 to 66.32 MiB for the Python OCR host. No allocator hooks, exact heap counts, peak attribution or native internal copy counts. OCR explicitly materialises 320000 grayscale bytes per frame.

The M3.1.4 experiment controller fixes a 16 by 40 training manifest. E1 reuses its OS lock and atomic checksummed storage with a serial shuffled schedule. Earlier M3 modeled monitoring losses cannot price physical resource use. M1 plan and execute retain internal routing, descriptor checks and conversion provenance even in D. The additional queue contrast excludes contention, search and parallel scheduling. Scalar and finite vector sums are synthetic throughput kernels, with possible inlining and overlap. Sub-ns means do not measure isolated latency. OCR covers the existing two-crop native extraction path on one clean rendered panel, excluding acquisition, RPC and answer selection. Python stage clocks are off in all arms. F measures the specified resource envelope, not every possible internal trace.

## Physical energy

The initial inventory display obscured the Windows Energy Meter. Explicit enumeration exposed RAPL_Package0_PKG, PP0, PP1 and DRAM. Local PerformanceCounter.CounterHelp specifies picowatt-hours. PDH raw differences times 3.6e-9 give joules. DRAM and the separate Power Meter read zero during inspection. Package and subdomains overlap. Use PKG alone. Whole-system, dedicated GPU and per-process joules remain unavailable. This is on-chip package accounting with unknown calibration and update lag. Polls averaged 44 microseconds over 100 reads. Two reads cost about 0.022% of a target 400 ms window in elapsed time. Their energetic effect is unisolated. Sleep windows still averaged substantial package power (median 23.1 W). No baseline subtraction.

| Task | M J/success | S J/success | F J/success | F/M paired change % [range] |
|---|---:|---:|---:|---:|
| Scalar | 3.58e-8 | 6.38e-7 | 8.64e-6 | 24224 [18394,51282] |
| 16 | 2.44e-7 | 7.14e-7 | 9.05e-6 | 3697 [2939,4217] |
| 1024 | 1.70e-5 | 1.86e-5 | 2.59e-5 | 50.8 [-7.65,92.9] |
| 65536 | 0.00146 | 0.00140 | 0.00132 | -9.91 [-26.0,2.84] |
| M1 | 2.00e-6 | 2.80e-6 | 1.32e-5 | 579 [314,929] |
| OCR | 0.355 | 0.402 | 0.345 | -5.8 [-34.5,9.34] |

Eight blocks use different counts per arm to get measurable windows. Package intervals include background activity, worker IPC and Rust warm-up. OCR warms outside. Repeat-M energy differences reached +56% on M1. Only large directional changes are persuasive. The energy CSV compares everything with M and includes supplementary wall medians and paired changes.

## Independent checks and decision

Separate standard-library reducers read raw records without importing the worker or controller. They check coverage, quotas, timing bounds and package endpoints and recompute paired statistics. This is an independent arithmetic audit by the same author, without external peer review or a second host. The raw timing records contain aggregated successes by construction. An incorrect result aborts before checkpointing. Checks use integer arithmetic for the scalar, known vector lengths, the 2 degree analytical result with unit, and rendered labels with source and crop geometry. Confidence is checked for consistency against a warm extraction, not independently calibrated. M1 frame refusal is probed outside timing. Existing CLI and regression tests additionally check conversion routes, stale evidence, ambiguity and errors. No faults were injected into the timed workload. The study cannot establish fault detection or field accuracy.

Width and task kind separate orders of magnitude here. A rough 270 ns fixed charge crosses 5% around 5.4 microseconds of useful work. This is an interpolation heuristic, not a tested prediction. Cache state, contention, stale device profiles and OCR scene changes require fresh evidence. E2 should compare no optional telemetry, one batch reading, static class bypass and sparse schedules at equal detection requirements. Even a 17 ns decision consumes most of the S overhead on cheap paths. Include lookup, invalidation and recalibration costs. Use bounded refresh after version or device changes and measure missed drift. Require net lifetime gains over the cheapest adequate fixed baseline before E3. If static schedules suffice, move to A1. Never bypass required validation or evidence capture.

## Reproduction

Intel Core Ultra 9 275HX, Windows 11 build 26300, rustc 1.100.1 release, Python 3.12.16, [M4 environment](m4.md), Tesseract 5.5.4, one OpenCV thread and OMP thread limit 1. Run on Windows with the named counter for the supplement. Use a fresh integer for new data. Repeating a number resumes compatible complete blocks. Keep the same machine and environment throughout. Energy counts use the committed timing summary.

~~~powershell
cargo build --release
target/m4-env/Scripts/python.exe experiments/e1.py 2
python experiments/e1_review.py target/experiments/e1/2/records.json
target/m4-env/Scripts/python.exe experiments/e1_energy.py 2
python experiments/e1_energy_review.py target/experiments/e1-energy/2/records.json
~~~

Observed run number 1. Raw SHA256 timing 36520ded477a0ee6ac6f56a6bedfa1da606a2168a7b7968975020d8fa34c0fe1 and package ae84b51d7e60e977d761e70e10627409662beb50939958228ee5e22a35972203. Raw data and checkpoints remain under ignored target. Timing checkpoint replay matched byte for byte. A fresh checkout reproduces the procedure and cannot recover the original raw blocks from the summaries.

Verification used cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets and cargo build --release. Ran target/release/ami with list, plan and run on fixtures/converted.json, run on frame-mismatch.json and time-mismatch.json under fixtures (expected refusals), and bench --iterations 100000. M1 release medians inline/reused/replanned were 229/248/274 ns including construction and 6.90/81.0/94.2 ns preconstructed. Different sequences and scopes preclude direct E1 comparisons. Ran target/m4-env/Scripts/python.exe -m unittest discover -s perception and uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments. M4 pins NumPy 2.2.6 which fails ten legacy version checks, so keep these environments separate.
