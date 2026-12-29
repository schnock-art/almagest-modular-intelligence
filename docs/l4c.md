# L4C | Reproduce the study

[Review](l4c-review.md) / [census](l4c-census.md) / [protocol](l4c-protocol.md) / [benchmark decisions](l4c-benchmarks.md) / [exhibition](l4c-gallery/README.md)

Use the repository's [M4 Python and O1 setup](sk.md) with assertions enabled and resvg-py 0.6.0. In PowerShell from the repository root run

~~~powershell
cargo build --release
$ami = ".\target\release\ami.exe"
$py = ".\target\m4-env\Scripts\python.exe"
& $ami language l4c graded
& $ami language l4c intention
& $ami language l4c ambiguity
& $ami language l4c dialogue
& $ami language l4c clarify
& $ami language l4c sufficient
& $ami language l4c reply "I decline"
& $ami language l4c preference
& $ami language l4c collaborate right left right
& $ami language l4c gallery
Start-Process .\docs\l4c-gallery\studio.html
~~~

The three dialogue views replay the same concrete garden example. Count is common to eight candidates. Colour reopens uncertainty. Bed reveals more bits but leaves both colours alive. Warm versus cool identifies the colour while four beds remain plausible. The example assumes a supplied palette and a cooperative response. The separate reply probe returns a tentative colour or abstention. Use only synthetic text in the command line because shells can retain history. No operational grant. Collaborate accepts left, right, reset and reject. Pass the whole choice history each time. Gallery checks the eight plates and returns the local studio path.

## Runs

~~~powershell
& $ami language l4c review 1
& $ami language l4c replay 1
# Different installation or build
& $ami language l4c benchmark 2
& $ami language l4c review 2
& $ami language l4c replay 2
& $py experiments/lc_extra.py
& $py experiments/lc_replies.py
& $py experiments/lc_cost.py
& $py -m unittest discover -s experiments -p test_lc.py
~~~

Run numbers 1 through 999. Benchmark starts or resumes under target/experiments/lc/N. Private compressed counters have an exclusive panel lock and atomic checksums over selected source digests, Python version, policy selection, seed and payload. They do not authenticate untrusted records. Use a new run for changed builds. The reviewer checks the development choice and reads calibration, regression and protected records. Calibration is a separate rehearsal without fitting. Replay regenerates every regression and fresh block, compares logical counters without timing, independently evaluates grade winners and every selected question's pairwise sufficiency, checks protected input separation and verifies challenge hashes. Run 1 also compares historical aggregates, overlap, shortcut and reply results. Fixed writer panels are under fixtures/l4c, preserved byte-for-byte. Locally retained author files with the same names under target must match the original seal. Do not use any of these cases for fresh language claims.

Run experiments/lc_external.py only with the registered local L4A image-free CLEVR v1.0 archive and original sealed prediction bank. It reuses the L4A sampler and reads cached predictions. See [rights, coverage and consented contribution guidance](l4c-benchmarks.md). No external input is required for the synthetic study or demos.

[Physical records](l4c-cost.json) list attempted, successful, wall ns, CPU ns and gross package J in each window. Stage values are mean ns, live and peak traced Python bytes. The script emits new windows. Do not replace old measurements. Counters ending in left sum remaining candidate counts. Each policy uses at most one question and receives at most one answer. No raw private interactions are released.

## Verification on the research workstation

Windows 11, M4 Python 3.12.16, Rust 1.100.1. Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (127 passed), cargo build --release, ami list, plan and run fixtures/converted.json, frame-mismatch and time-mismatch refusals and bench --iterations 100000 (91.21 ns median reused preconstructed pair). M1 energy unavailable, separate PDH readings for L4C.

M4 unittest ran 161 experiment tests excluding test_m31* and 10 perception tests. Ran 22 legacy tests via uv run --offline --no-project --with numpy==2.3.5 python -m unittest test_m312 test_m313 test_m314 with PYTHONPATH=experiments. Ruff format and F checks passed on 14 new Python files. Ran all L4C modes including benchmark, review and replay on 1. The alternate run 2 is illustrative. All eight interactive paths and reconsider, reject and free choice passed in a Node DOM stub. Browser layout was not manually evaluated.

Ran L4B and L4A review 1, replay 1 and gallery, X choice-review and audit-choice 2 and beyond, X review and replay 1 and gallery, l1 review 1, l2 compare 1, l21 review 2, l22 and l3 review 1, school review and population 1, composition review 3, variation, invariant, knowledge, o1, analogy, development, environment and environment persistence review 1. Checked school, composition, variation, invariant, knowledge and analogy galleries. M4 Python ran audit_sk, audit_f12, audit_a43, audit_k1, audit_o1, audit_i12, audit_env, audit_b31, audit_d32, audit_a42, l_audit, l23_audit and m5_audit on 1, audit_f34 on 3, audit_xc and l21_audit on 2 and l_verify. No human collection, external participant contact or training.
