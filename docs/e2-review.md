# E2 | Can monitoring pay for itself?

**Proceed to A1. Defer E3.** The 1% adaptive arm alone cleared the registered information and median overhead gates. No eligible nonadaptive comparator remained, so the matched-quality advantage is unresolved. Even against the near-miss batch control, adaptive saving was -0.37% with a paired interval of [-1.11%, +0.37%]. The evidence does not support deployment. Keep batch accounting as a simple research control.

[Registration](e2-protocol.md) committed at 5f553d1 on base c1418a3. [All arm measurements](e2-measurements.csv) and [post-registration sensitivity](e2-sensitivity.csv). No execution defaults changed.

## What we paid

Each block times 16 complete lifetimes per arm, 2,787,904 checked successes in total per arm per block. Medians below are for that entire interval. CPU is pooled process time. Percentages are medians of paired wall differences against off, with sorted ranks 4 and 13 in brackets. Repeat-off was +0.47% [-0.42, 1.37]. Noise spans most differences among cheap schedules.

| Arm | Wall ms | CPU ms | Overhead % | Package J | Gross microjoules/success | Over budget / 16 |
|---|---:|---:|---:|---:|---:|---:|
| Off | 177.95 | 174.8 | reference | 4.89 | 1.75 | 0 |
| Full | 920.28 | 916.0 | 416.56 [414.15,419.07] | 26.62 | 9.55 | 16 |
| Fixed 1/16 | 227.58 | 226.6 | 27.46 [27.02,28.36] | 6.37 | 2.28 | 16 |
| Batch | 179.18 | 176.8 | 0.65 [-0.11,1.22] | 5.01 | 1.80 | 0 |
| Static | 179.52 | 177.7 | 0.89 [-0.03,1.45] | 5.28 | 1.89 | 0 |
| Cache | 179.13 | 174.8 | 0.56 [-0.39,1.28] | 5.01 | 1.80 | 0 |
| Analytical 1% | 183.19 | 181.6 | 2.68 [2.10,3.48] | 5.22 | 1.87 | 15 |
| Analytical 5% | 189.81 | 187.5 | 5.95 [5.49,7.28] | 5.15 | 1.85 | 15 |
| Adaptive 1% | 180.14 | 177.7 | 0.98 [-0.34,1.67] | 5.23 | 1.87 | 8 |
| Adaptive 5% | 179.92 | 179.7 | 0.79 [0.24,1.33] | 5.71 | 2.05 | 1 |

1% and 5% are monitoring targets, never safety limits. Other arms use 5% for scoring. Even the qualifying policy exceeded its target in half the blocks. Batch had less than 1% median overhead on each history. No clear energy advantage emerged for sparse monitoring. Relative to batch, adaptive 1% package energy changed by +11% [-13.8,46.1]. Full rose 461% [388,527].

## What we learned

Eligible predictions exclude first use of a key, including the revision change. All aware arms forecast every eligible batch. Off and its repeat covered zero. The target is the median independently timed off batch at the same position across blocks, divided by task count. Forecasts are fixed before that batch. Errors are absolute percentages pooled across first repetitions. The previous observed batch mean includes the policy's own detailed observation. This deliberately tests how well a naive profile transfers to unobserved execution. It does not test a bias-corrected estimator.

| Arm | Short scalar median / p90 % | Stable M1 | Mixed held out | Revision and drift | Batches watched % |
|---|---:|---:|---:|---:|---:|
| Full | 17717 / 18132 | 471 / 477 | 265 / 4394 | 174 / 183 | 100 |
| Fixed | 1153 / 1246 | 29 / 33 | 24 / 294 | 12 / 15 | 100 |
| Batch | 8 / 78 | 1.9 / 4.9 | 1.0 / 7.8 | 1.5 / 3.8 | 100 |
| Static | 32 / 178 | 0.3 / 4.9 | 0.9 / 5.8 | 1.5 / 3.7 | 47.7 |
| Cache | 31 / 191 | 7.5 / 9.0 | 1.3 / 10.4 | 3.0 / 67 | 9.1 |
| Analytical 1% | 31 / 138 | 2.2 / 6.6 | 2.4 / 20.3 | 2.1 / 4.7 | 100 |
| Analytical 5% | 37 / 137 | 6.3 / 8.1 | 5.9 / 25.1 | 5.8 / 9.3 | 100 |
| Adaptive 1% | 16 / 33 | 0.3 / 5.8 | 0.7 / 7.8 | 1.4 / 3.7 | 48.4 |
| Adaptive 5% | 14 / 141 | 0.4 / 5.0 | 0.9 / 7.7 | 1.6 / 3.7 | 71.5 |

The scalar tail alone separates batch from a pass. Only 48 scalar forecasts per arm were scored. First batch wall for batch accounting ranged from 11.1 to 46.8 microseconds and the fourth from 10.7 to 12.0. Replacing the off median with the repeat-off median yields p90 of 78.2% for batch and 33.1% for adaptive 1%. Against individual paired off batches both fail (60.9% and 55.4%). This sensitivity changes the target and does not replace the registered score. Short-history superiority is fragile. Do not infer that the 1% schedule reliably improves accuracy over 5%.

Cache missed all 16 hidden changes. Every other aware policy caught all within four batches. Adaptive 1% signalled zero to two batches after onset (median one), adaptive 5% zero to one (median zero). Others signalled immediately. Static benefits from an aligned shock. No random-phase or gradual drift claim. False positive rates were below 0.5% of eligible pre-shock predictions. Post-onset predictions were excluded from that denominator. Repeating a checked reduction three times perturbs physical work but does not model complex contention.

## Mechanism and accounting

The [architecture](architecture.md) defines the session and key. Scalar arithmetic, M1 plan plus execution and finite checked vector sums follow E1. The worker checks each answer against integer arithmetic, 2 degrees with unit or vector length, retains the M1 plan and validates the frame refusal before timing. The held-out width is 257. A revision forces a miss without changing the mathematics. All arms have identical task work, including the hidden repetitions. No OCR, learned model, routing intervention or hard-budget admission is involved.

Observation, scheduling, memory initialization, updates, buffer growth and destruction are inside lifetime wall. The common harness includes batch clocks, records and a fixed memory layout even for off, which skips profile search. Cost is relative to that harness. Per-event wall and CPU readings plus JSON overwrite a reusable buffer. Full minus off per task was 261, 271, 265 and 266 ns for scalar, M1, mixed and change histories. All fit H3 here. Event duty was 100%, 6.26%, 0.247% and 1.062% for full, fixed and the two analytical arms respectively. All others use zero detailed events. The analytical formula omits stride checks, rounding up to at least one event per observed batch and feedback from instrumented estimates. The measured charge alone does not predict total schedule cost. H1 is supported against these detailed baselines. H2 is unsupported.

The profile store was 584 bytes for eight slots. Maximum worker RSS was 4,829,184 bytes, a post-interval process snapshot including shared runtime costs. Diagnostic 50000-iteration probes used an illustrative 60000 ns reading only to exercise updates. These are measured code timings, never substitutes for task consumption. Warm scheduling took about 7 ns and fresh setup plus initial update about 16 ns in aware arms. The measurement CSV gives observed first-use and subsequent calibration batch excess over the off position median. Both adaptive medians were 100 ns, near clock resolution. Subsequent calibration includes the second start-up reading and post-change refresh. These differences include noise and workload variation.

The sustained prefix is the first stable M1 batch count after which all remaining paired median cumulative batch-wall differences versus batch accounting were strictly negative through 32. Adaptive 1% never crossed. Adaptive 5% crossed at 29 but failed accuracy. These descriptive prefixes exclude history initialization and teardown and are noisy even for off. Do not extrapolate a lifetime break-even. The full gate includes those costs.

## Audit and limitations

An independent Python reducer reconstructs each first repetition's keys, skip counts, seeded schedule, prior mean, age, observation count, alarms and event quotas. It checks all blocks, positive counters and enclosing times. This is a same-author software audit. Later repetitions supply lifetime costs only. Worker assertions guard correctness throughout. The controller cannot supply evaluator readings to the profile. The first attempted run blocked on a second stdin reader before any block completed. A single iterator fixed the handshake before restarting. No measured blocks were removed.

The Windows package meter uses E1's verified RAPL_Package0_PKG picowatt-hour readings times 3.6e-9 J. Endpoints bracket the go/done handshake including host activity, excluding warm-up and report serialization. No process-level energy attribution. CPU is kernel plus user time with coarse 15.625 ms increments. The fixed suite order, one host, dependent positions, limited seeds and multiple comparisons constrain the sign intervals. Intervals describe paired block medians without familywise correction. The 1% pass uses the median rule exactly as registered. A conservative upper bound would fail. Before reopening E3 require repeatable short-history results, matched simple controls, varied shock phases and demonstrable savings including profile maintenance.

## Reproduction and verification

Intel Core Ultra 9 275HX, Windows 11 build 26300, rustc 1.100.1 release, Python 3.12.16 in the [M4 environment](m4.md). Requires the E1 Windows counter. Use a new number on a different machine or build. Same number resumes matching blocks. Run 1 SHA256 afb9e76ce234847149ff156cbaa1e762cef63b5938d69fb7373da7957faf5931 replayed byte for byte. Raw records remain in ignored target. Summaries alone cannot reconstruct raw blocks.

~~~powershell
cargo build --release --bin e2
target/m4-env/Scripts/python.exe experiments/e2.py 2
python experiments/e2_review.py target/experiments/e2/2/records.json
python experiments/e2_sensitivity.py target/experiments/e2/2/records.json
~~~

The primary CSV uses ms per block, J per block and per success, peak sampled RSS and store bytes, percent overhead and ranks, budget exceedance counts, monitoring percentages, diagnostics in ns, detection counts and zero-based delay, false alarm percent, eligibility, prefix, per-history error percentages and minimum coverage fraction. None means unavailable. Sensitivity gives paired saving and energy percent changes versus batch with ranks, per-history overhead versus off and alternate scalar tails.

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (84), cargo build --release, uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments (44) and target/m4-env/Scripts/python.exe -m unittest discover -s perception (8). Ran target/release/ami list, plan and run on fixtures/converted.json, run on fixtures/frame-mismatch.json and fixtures/time-mismatch.json with expected refusals, and bench --iterations 100000. Preconstructed inline/reused/replanned medians were 6.85/79.81/93.35 ns. These checks are separate from the E2 timing matrix.
