# L4D | Comparative linguistic architecture and computational economics

[Scientific review and forecasts](l4d-review.md) / [census](l4d-census.md) / [protocol](l4d-protocol.md) / [lock](l4d-lock.json) / [exhibition XX](l4d-gallery/README.md)

Use the [M4 and O1 setup](sk.md), assertions on. From the repository root in PowerShell

~~~powershell
cargo build --release
$ami = ".\target\release\ami.exe"
$py = ".\target\m4-env\Scripts\python.exe"
& $ami language l4d compare
& $ami language l4d candidates
& $ami language l4d delegate
& $ami language l4d attribute
& $ami language l4d validate
& $ami language l4d route
& $ami language l4d economics
& $ami language l4d review
& $ami language l4d replay
& $ami language l4d gallery
~~~

Compare uses archived construction parameters. Candidates includes an illustrative public menu. Attribute switches the evidence while holding the two possible bindings fixed. Review arrays contain numerator, denominator, estimate, lower and upper bounds. Relative reductions use one minus the ratio. Replay checks public seals, deterministic scores, controlled outcomes and every typed alternative in original and changed worlds. Gallery reconstructs trusted bytes before rasterisation. No model server needed.

With original private run 1 and B1 data only

~~~powershell
& $ami language l4d private
& $py experiments/audit_ld.py
~~~

Private displays the actual four-proposal rankings for the three exhibition clauses. Audit reopens keyed records, recomputes the development lock and logical results, independently recounts strict JSON decisions, checks physical totals, external scores, scope tests and artwork. Timings cannot be regenerated exactly. External replay requires the existing target/experiments/ld/external/predictions cache or the [L2.2](l22-review.md) environment and weights. Use experiments/ld_external.py with the approved B1 archive. It can populate the local cache on first use. No evaluation labels enter the translator.

For a separate hardware replication only, require the same installed E4.2 model digests, runtime, counters and isolated server setup. Use an unused number with experiments/ld_infer.py dev N then run N under M4. Run checks the development choices first. Interrupted jobs resume at missing keyed records, failed responses remain charged. Inspect server logs for placement. With PYTHONPATH=experiments call ld_review.results("N") and ld_cost.cost("N") from M4 Python, replacing N with that number. Store privately. Do not overwrite run 1 or treat this exposed panel as fresh. Pilot and gallery writers use exclusive output files. The extra, sensitivity and private audit scripts are run-1 analyses.

## Accounting

Windows 11, Intel Core Ultra 9 275HX, 24 cores, 33.7 GB RAM, RTX 5080 Laptop 16,303 MiB driver 616.87. [Pilot and exact pins](l4d-pilot.json), [model terms](e42-hardware.md), [timing and energy](l4d-cost.json), [stage windows](l4d-extra.json), [selected calls](l4d-sensitivity.json). Ollama 0.40.15 local private loopback, Qwen2.5 Coder Q4_K_M, 494M and 7.6B, installed tags 0.5b and latest pinned by digest. Same family preferred. No matching installed intermediate model. Other families and larger assets excluded to limit confounding and expenditure. Logs confirmed eight threads and GPU offload 25/25 and 29/29. Small CPU had zero model VRAM. Context 4096, batch 512, seed 112000, temperature 0, caps 32/64. Cold first request walls CPU/small/large 907/1643/2545 ms including reported loads 549/1466/2371 ms. One warm-up per session. No inference retry. Eighteen pilot, 240 development and 2,720 protected calls excluding warm-ups. Protected blocks took 159.68, 231.16 and 25.86 s small GPU, large GPU and small CPU. Order randomised within case, models blocked. Cache and background load may differ.

|400 paired attempts|Issued|Correct|Wrong|Calls|Wall s|ms per correct|Package J per correct|Device J per correct|
|---|---:|---:|---:|---:|---:|---:|---:|---:|
|Scope|320|211|109|0|0.00322|0.015|see batch|unavailable|
|Small direct|400|79|321|400|21.75|275|12.76|15.39|
|Small typed|400|113|287|400|22.90|203|9.50|10.95|
|Large direct|400|245|155|400|37.36|152|5.95|11.71|
|Large typed|400|296|104|400|40.39|136|5.36|9.93|
|Large validated|394|290|104|400|40.40|139|5.47|10.13|
|Large assisted four|400|280|120|400|69.42|248|9.06|24.17|
|Fallback|400|266|134|80|8.29|31|1.21|2.34|
|Disagreement|400|277|123|250|25.57|92|3.67|6.79|

These are endpoint successes including accidental matches. Selective error is wrong divided by issued. Wall sums warm observed calls plus timed routing, local computation and equality check against precomputed independent outcomes. Small direct is inference only. No charge for external reference construction, model residency between calls, experiment logging or offline audit. Routes simulate selection of cached calls, including misses of the cheap route. They share the same costs for reused responses. Fallback's unmatched wall contrast is 77.8% (69.2 to 85.6), outside the equivalence gate. No cold switching or throughput batching claim. The oracle best of scope, small typed, large typed and large direct reached 357. It is unavailable to routing.

PDH package and NVML whole GPU are gross inference-window deltas. Each listed learned route has valid aggregate windows. Local checks outside inference have separate batch measurements. Do not add the domains or infer wall-socket energy. CPU-only GPU counters include background work. Short calls are sensitive to counter cadence, especially sampling at 50 ms and endpoint reads. Device residency about 484/4755 MB, server-tree peak working set about 848/1151 MB small/large, CPU peak 721 MB. Free device memory is also logged, with background users. Single GPU small/large medians 56.8/102.2 ms, process tree CPU totals 26.81/43.47 s. Both reported 46,810 prompt tokens and generated 1,419/1,594. Prompt evaluation 8.71/12.48 s and decoding 4.38/17.40 s. Four lists generated 5,200 each. Tokenisation alone unavailable. CPU small median single 187.95 ms, 73.77 CPU s for 40 calls, 11/40 codes correct against GPU 9/40. Agreement 37/40 single and 36/40 direct. Treat CPU as a placement check.

Repeated local windows randomise six stages across three rounds of 150 complete batches of 400. Each array is wall ns, process CPU ns and gross package J. Separate tracemalloc peak bytes for one batch. Mean per request in microseconds was 3.58 read, 5.98 full record including validation, 1.15 validation, 0.26 execution, 0.26 changed-world execution, 3.98 read through endpoint check. Checked windows used 38.64 gross package J across 94,950 repeated successes, about 0.41 mJ per success. Repetition confers no additional statistical evidence. Controlled channel ns include constructed lookup, mathematical checks and question selection by channel. They exclude real sensing and response delays. No isolated production memory or clarification latency.

The observed wall, coverage and success frontier among these static alternatives runs through rules, fallback, disagreement and large single. Large single also has fewer errors than either mixed route. Large direct loses to fallback on these warm endpoints. Small buys lower residency only among learned options. Adding energy and memory changes the objective. No weighted optimum or live interaction frontier was estimated.

## Verification and rights

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (127 passed), cargo build --release, list, converted plan/run, frame/time mismatch failures and bench --iterations 100000. Median ns per pair inline/reused/planned 223.926/252.344/271.494 and preconstructed 7.637/91.396/100.230. M4 unittest 175, perception 10 and separate NumPy 2.3.5 legacy 22 passed. All eleven L4D commands and private audit passed. Ruff format passed. Ruff F checks flagged F821 for judges in the frozen two-pass panel reader. It is assigned after the fixed first pass before the second uses it. Kept the keyed file unchanged and verified the rest with that file-specific exception.

Historical release reviews and gallery checks covered L4A through L4C.1, X1 and X1.1, school, composition, variation, invariant, knowledge, analogy, O1, development and environment. Ran language L1, L2 comparison, L2.1, L2.2 and L3, E4.2 review 2 and independent Python audits for these language stages, E4.2, X1.1, school, F3/F4, A4.3, F1/F2, K1, O1, I1/I2, I3, I3.1, I3.1b, I3.2, A4.2 and M5. Historical veto replay also checked. No new training, human trials, sensor acquisition or production activation.

Codex review 2026-12-30. Actual uses follow [registered rights](l4d-protocol.md) and [follow-up](l4d-followup.md). Original AMI synthetic fixtures and code MPL 2.0, writing CC BY 4.0, original aggregate data and procedural artwork CC0. [Author seal](l4d-seal.json) / [judges](l4d-judges.json). Only derived AMI construction choices, no raw model logs, replies, weights, personal data or private external identifiers in Git. Qwen local evaluation only. [CLEVR v1.0](https://cs.stanford.edu/people/jcjohns/clevr/), Justin Johnson et al., Facebook 2017 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), sampled validation questions with converted scene programs and aggregate comparison. Retire 5,423 groups. No distribution of source examples, training or onward exchange. Preserve [other dataset holds](l4c-benchmarks.md) and [repair leads](l4c1.md).
