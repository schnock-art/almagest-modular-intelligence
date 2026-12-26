# A2 | What survives a change of observation?

**Reuse the template when the task and capture context are stable. Keep the handwritten path as the efficiency baseline.** Rebinding saved 21-28% of fresh typed reasoning time on this stream. The full text round trip cost much more. Neither difference established an end-to-end advantage at the scale of OCR. The physical development frames expose the present geometric limit.

[Registration](a2-protocol.md) at a428dac on 0f79f16. [Contracts, CLI and replay](a2.md), [architecture](architecture.md), [measurements by cell](a2-measurements.csv).

## Protected comparison

The 12 rendered observations used the registered decimal pairs and crop offsets. Selection alternates between fully inside, touching the far edge and one pixel outside. A separate development panel supplied the CLI fixture. Frozen actual tokens, ideal tokens and 30 challenges gave 54 cases for each of three tasks. All 162 matched the independent Python oracle and all four routes agreed on structured outcomes. Successful typed traces also matched fresh immutable A1 execution. The oracle uses Decimal with outward rounding, corner checks and endpoint enumeration on these cases. Challenge labels cover stale capture and region identifiers, revisions, transformed geometry, swapped labels, incompatible units, low scores, duplicates, conflict, malformed decimals, negative rounding and partial evidence. Additional Rust tests exercise changed descriptors and old-template rejection. These finite checks are a same-author implementation audit, without independent peer replication.

All routes deliberately share M4 validation and the adapter. The Python comparison checks full facts, token indices, source and region binding and truth on accepted cases. On rejected cases it checks the expected error category. Rust additionally checks exact route agreement including the failure reason. This separates predicate and representation changes from OCR quality. No disagreement was removed from the protected comparison.

**Perception errors matter even when a predicate agrees.** Only nine of twelve rendered frames retained both intended signed values and units. OCR gave 195.1 for 15.1 at score 81, an extra dash before -2.0, and 35.0 for 33.0. The malformed negative was rejected for all queries. The other two numerical errors changed the warmer result from unknown to false and from false to unknown respectively. Joint was also affected. Threshold-only agreement would conceal corrupted readings. No score-to-temperature error bound is justified.

The timing stream includes all eleven admissible records, even the two plausible wrong readings. One clean definitive record is also repeated separately. The stream produced 3, 3 and 4 unknowns for selected, warmer and joint. For strict cost per correct definite decision we charge all work and require both rendered values correct even on a single-label query. Denominators are 7, 7 and 6 per eleven admitted records or per twelve acquired panels. The CSV uses these frozen-run counts. Recheck the labels before reusing the reducer on a different OCR build.

## Physical applicability

Two local 1280 by 720 recordings from the earlier M4 development manifest were independently hash-checked and kept separate because revision decreased from 5 to 2. The first has no supplied label. On the second the existing M4.4.1 perspective route recovered the documented A 15.2 C and B 34.6 C. Full-frame grayscale A2 rejected the first for low score and the second for a missing reading across all queries. Zero accepted physical decisions. Perspective correction changes the coordinate map and preprocessing. Passing a bounding rectangle as though it were exact would weaken the task. This is a development regression only. No new capture, private pixels or physical generalisation claim.

## Reasoning on changing observations

Median wall ns per task. Intervals are sorted paired percent ranks 3 and 10 across 12 shuffled blocks. H2 compares reusable with fresh. H3 compares fresh with text.

| Query / A1 steps | Fixed | Fresh | Reuse | Text | Reuse saving % | Fresh versus text % |
|---|---:|---:|---:|---:|---:|---:|
| Warmer / 3 | 746 | 1038 | 902 | 5308 | 20.8 [12.0,22.1] | 80.2 [80.0,82.1] |
| Selected / 10 | 748 | 1109 | 955 | 5985 | 23.9 [15.0,25.1] | 79.0 [78.6,81.4] |
| Joint / 22 | 807 | 1213 | 887 | 5409 | 27.7 [26.0,28.4] | 77.6 [77.2,79.1] |

H1 passed on the tested envelope. H2 and H3 met the registered per-query gates. Medians of paired percentages differ from ratios of marginal medians. The fixed implementation remained fastest by median. Different recipes vary in work and memory behaviour, so their timings do not establish a per-step law. Reuse throughput ranged from 1.05 to 1.13 million tasks/s. For repeated immutable inputs, reusable costs were 787, 815 and 859 ns respectively, saving 23.1%, 24.1% and 28.4%. These inputs still undergo full validation.

| Stage on repeated record, ns | Warmer | Selected | Joint |
|---|---:|---:|---:|
| Compile template | 212 | 228 | 328 |
| Adapt only | 650 | 710 | 659 |
| Bind including adaptation | 668 | 661 | 660 |
| Execute bound and build decision | 115 | 122 | 155 |
| Reject changed device, rebuild and bind | 1007 | 957 | 1051 |
| Serialize input | 929 | 908 | 994 |
| Parse input | 3288 | 3290 | 3033 |
| Serialize decision | 290 | 318 | 295 |

Stage medians come from separate loops. Adaptation occasionally exceeds inclusive binding, an indication of timing variation. Do not add them as a precise decomposition. The first binding still pays for construction. Dividing construction by the repeated-input fresh-minus-reuse gap gives 0.63-0.98 tasks, an unstable estimate near one. On streams, pairing the compile diagnostic with the same block's gap gives a one-to-two task crossing when positive. Two blocks each for selected and warmer had no positive gap. Count the second use as the earliest plausible structural saving. No claim of a measured single-call crossover.

The E1-style Windows package counter measured gross energy. Stream reuse cost 26.3, 32.4 and 27.9 microjoules per admitted warmer, selected and joint request. Charging numerical errors and unknowns to correct definitive successes gives 41.4, 50.8 and 51.1 microjoules and 1.42, 1.50 and 1.63 microseconds respectively. Text cost 167-174 microjoules per admitted item. These short power windows include background activity. Do not attribute the difference to a particular process.

## End to end and data movement

Each block shares one warm render, frame creation, pixel digest, exact crop and M4 extraction pass. It must reproduce frozen evidence exactly. Each route then pays for Python encoding, a local file, one CLI process per twelve panels, Rust parsing, reasoning, JSON output and Python parsing. Median acquisition was 11.86 ms per panel, the subsequent bridge and task roughly 1.03-1.09 ms. Total medians ranged from 12.87 to 13.39 ms and 0.387 to 0.422 gross package J per panel. These totals sum two measured stages. They exclude engine startup, camera waiting and GUI display. Shared acquisition induces dependence. Microsecond reasoning differences cannot explain the millisecond variation. The full serialization comparator adds another round trip on top of common transport. No conclusion about a minimal codec, binary transport or language models follows.

Every OCR extraction materialises 320000 grayscale bytes for two rows. Each template occupies 600 bytes inline and retained 927 heap bytes on this input. Binding is 456 bytes inline including up to six replacement slots. Maximum timed worker RSS was 4,767,744 bytes. The allocation worker uses a separate counting System allocator. For 11 changing inputs, fixed and already-compiled reuse each requested 187 allocations and 5,582 bytes. Fresh requested 264 and 15,779 bytes. Text requested 660 and 68,373 bytes. One repeated Rust input encoded to 1,448 bytes. The result contains copied IDs and adapted facts. The borrowed binding retains access to the original tokens. Counts describe Rust allocator requests, without cache, stack traffic or Python/native OCR allocation attribution.

## Limits and next decision

The transferred operations are A1 point and region literals, containment, interval comparison and conjunction. The executor gained a private checked literal substitution path. Public immutable semantics remain available. Manual work supplied the three recipes, exact crop restriction, token admissibility, decimal conversion, signed difference, vertical separation and context policy. No learned mapping or autonomous transfer was tested. The instrument is a support row, not a detected object silhouette. The typed boundary still decodes OCR text. It does not require explanation text for internal reasoning.

Proceed to a limited E4 comparison of a persistent worker, current file bridge and fixed pipeline across longer sessions at matched correct coverage. Include acquisition, power regime, cold start and maintenance. First obtain independently labelled physical sessions and test exact polygon or calibrated transformations before claiming practical physical performance. A3 can use these contracts as controls once held-out domains, misleading mappings and independent references are available. Do not promote template reuse into the visual application on this evidence.

## Reproduction

Intel Core Ultra 9 275HX, Windows 11 build 26300, rustc 1.100.1 release, Python 3.12.16 and the [M4 environment](m4.md), Tesseract 5.5.4, grayscale and one OpenCV thread. Run from the root using a new run number. Repeating the controller with the same frozen inputs and binary resumes completed blocks. Do not overwrite an existing freeze.

~~~powershell
cargo build --release
target/m4-env/Scripts/python.exe experiments/a2_freeze.py freeze 2
target/m4-env/Scripts/python.exe experiments/a2_audit.py 2
target/m4-env/Scripts/python.exe experiments/a2.py 2
target/m4-env/Scripts/python.exe experiments/a2_review.py target/experiments/a2/2/records.json
target/release/a2-alloc target/experiments/a2/2/stream.json
~~~

The M4 environment also runs experiments/a2_freeze.py physical with the historical two-entry manifest path. Raw data are local under ignored target. Run 1 frozen actual SHA256 811e6f4ece28e756a07852bec33c48f9412d239350b42e6ba89fd4cd6400bfe7. Results SHA256 50cf85b42f0babca6d510b5f02bc0a339de2714bdffb487be08d68d811c918bf matched checkpoint replay. Summary rows report ns, reciprocal throughput, package J per item, strict cost per correct definitive decision, paired savings and ranks, median outer/worker time ratio, maximum RSS bytes and applicable end-to-end stages.

A short joint pilot chose fixed worker counts. Each cell warms 256 operations. Each block times 165000 fixed, 132000 fresh, 165000 reuse and 22000 text items per query and input regime. There were 34,848,000 timed reasoning tasks, 288 separate diagnostics and 144 end-to-end cells. Reuse includes one cold template per timed batch. Every timed reasoning result is compared against a checked reference including source and adapted facts. RAPL_Package0_PKG raw differences times 3.6e-9 give joules. Package intervals also include IPC and reference setup. The largest median outer/worker ratio was 1.006. No idle subtraction. Nominal paired sign coverage is about 96% under independent continuous blocks. Shared data, one machine and multiple comparisons limit inference. No block was dropped.

Verification ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (95), cargo build --release, uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments (48), and target/m4-env/Scripts/python.exe -m unittest discover -s perception (8). All passed. Two initial Rust test expectations for signed microdegree rounding were corrected against the independent Decimal oracle without changing the implementation. The reducer uses Python 3.12 because the host's older Python lacks strict zip. Also ran release ami list, plan and run on fixtures/converted.json, expected refusals on frame-mismatch.json and time-mismatch.json, and bench --iterations 100000. M1 preconstructed inline/reused/replanned medians were 7.12/82.15/99.27 ns.
