# R5.1 engineering review · 1 January 2027

[Registration 4682b3c](r51-protocol.md) · [Census 343144f](r51-census.md) · [Guide](r51.md) · [Exhibition XXIII](r51-gallery/index.html)

Ready for operator evaluation. No protected R5.1 outcomes. No execution defaults changed. No change to the frozen M6 worker or evidence. The original [M6 comparison](m6-results.md) remains the historical result.

## Engineering evidence

Windows 11 x64, Intel family 6 model 198, Rust 1.100.1, M4 Python 3.12.16, psutil 7.0.0. CPU-only. Pilot completed 44 cells, 413,812 scheduled units in 5.97 s with 1,612,049 logical bytes before summary. Pilot and Smoke are development evidence only.

- The first Pilot stopped because the Python heterogeneous oracle carried a prior width into a cheap revision. Corrected the oracle and kept the failed attempt separately. The successful Pilot recorded 76 blind errors and no validated disagreement. At four resident slots the original selective rule won the eligible development comparison in 17.6939 ms. Adaptive took 34.3870 ms. F10 keeps the selected rule.
- Four-block seasonal Pilot wall totals were 32.3333 ms for fixed tiers and 14.2506 ms for eviction with LRU. Both answered correctly. The archive restored 352 records but paid for validation, writes, reads and final sync. Whether that explains the difference requires the stage evidence. No claim of device-cold behaviour.
- A direct binary regression then revealed different input angles on shift and mixed. Restored the original input schedule on those two streams. The heterogeneous development selection used its own unchanged schedule. The regression now compares every answer, hit count and eviction count for three policies on two M6 streams. R5.1 timings include expanded tables and instrumentation. Do not substitute the old worker's timing in the new paired contrasts.
- Three development probes at 10,000 requests per arm using seed 230000 exercised heterogeneous, shift and seasonal lifetimes. All passed independent checks. Registered Smoke completed 22 cells and 230 arm rows in 1.52 s. All 37 incorrect outputs occurred in the blind negative control. No unsafe validated release. Gross package segment 34.26 J including controller work. No whole-machine or per-policy energy result.
- A separate rehearsal resumed from one intact paired cell and archive directory and passed all 22 cells. A stopped disposable reader was followed by a new process verifying eight unchanged records and a byte-identical snapshot. This does not test a power loss. Truncated writes are controlled fault copies. No historical record was removed.

## Verification

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets --quiet (131 passed), cargo build --release --locked --offline and the script's release build. Ran M4 Python -m unittest test_r51 test_m6 test_b2 test_b21 test_b3 test_exam31 from experiments (43 passed). Mock reductions include all twelve scores, signed losses, unequal quality, incomplete evidence and the four decisions.

Ran M6 Comprehensive Audit (14,208 rows), experiments/b221_diagnose.py (314 audit records and 25 calibration), experiments/audit_exam31.py and experiments/seasons.py --check. Historical checks refer to their original rights records. No new historical inference. Other legacy campaigns and M1 performance measurements were outside this extension.

Ran R5.1 Preflight and DryRun for Comprehensive, Run / Status / Resume / Audit / Analyze for Smoke in private temporary locations, the direct JSON demonstration, and experiments/spring.py with and without --check. Tested navigation and twelve beds on all seven plates in Node with a mock DOM. No browser visual inspection.

## Limits

The shift intervention assumes a globally announced revision. Suspension and demotion can rank identically in this stream. Useful displacement counts are offline proxies. Selective validation and full reconstruction have different algorithms. No comparison can isolate metadata alone from checking arithmetic. The experience probe uses trusted processes with restricted input payloads, not an OS security boundary. It deletes nothing. Transplant passes only a scalar procedure. Removal and equalisation produce identical exam inputs. The paired construction intentionally loses provenance. No inference about subjective memory follows.

Logical tier costs exclude kernel buffering, allocator internals and audit arrays. Persistent trial archives survive exit. The compact tier and archive use direct mapping and can collide. A file hit may be served by RAM. Coarse process CPU samples can miss short work. Eligibility depends on individual verification and the registered budgets. Do not infer the cause of the M6 reversal or select a production policy from engineering timings.

## Rights and release

Codex review, 1 January 2027. [Census rights](r51-census.md) unchanged. Actual use limited to original AMI R51/1 synthetic integer graphs, angular tables, paired observations, private development fault copies and [M6](m6-results.md), [B3.1](b31-review.md) historical checks. No external media, new software dependencies, imported data, model inference or teaching. The gallery transforms seed 64 worker results into original flower geometry and reports one local timing per strategy. Original aggregate measurements and art CC0, prose CC BY 4.0, source MPL-2.0 under [project terms](../LICENSING.md). Keep binaries, trial directories, manifests, timing traces and historical inputs private. Recheck the protected run before releasing further aggregates.
