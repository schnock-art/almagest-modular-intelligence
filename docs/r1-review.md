# R1 | Can a rejection be useful later?

**Keep small structured memories and test transfer in A3 + R2.** A failed trial can tell us when to change our mind. In run 1, sequence 2, the alternative cost 0.369 ms against 1.316 ms with 2.634 ms setup. One use did not pay. At epoch 11 demand rose to 20 uses. Repricing the same measurement crossed the three-call break-even without another probe. The opposite failure appears in sequence 6. A silent improvement was invisible indefinitely under summary reuse. An eight-encounter refresh found it.

[Registered design](b1-r1-protocol.md), worker freeze 037229b, [measurements](r1-measurements.json), [allocation counters](r1-allocation.csv), [additional physical design](r1-live-protocol.md), [physical results](r1-live.json). Raw SHA256 3133c264b17fe793046ad591303dd0fc89ebca26be300cbb2df4830de16036ab.

## Inference

Fresh release probes under 32 head/companion combinations. Held out from pilot constraints. Head pairs compare fresh vectors with hand or reuse, fresh graph or integral with cached plans. Each cluster shares its two blocks of three shuffled timing pairs among ten sequences. Each sequence presents 24 encounters. Endpoint multipliers, changes of host and version, noise, demand and setup fees are controlled replay inputs. No claim of physically switching hosts. Policies are deterministic authored rules. There is no learning. Frozen E4 and E4.1 measurements never entered the replay.

One probe pays the sum of all six first-block timings. The first-block medians inform decisions, while separate second-block medians score service, including setup once per enabled encounter. The worker receives no service outcomes. It consumes rows in order, reading the probe fields only at trial time. This is a code boundary within a trusted evaluation process. All policy timings include the in-memory store, eviction and midpoint serialization and recovery, excluding shared outer data creation and transport. File persistence is optional and measured separately. No fabricated energy or conversion of stored bytes to seconds.

| Primary contrast | Paired mean | Adjusted interval | Outcome |
|---|---:|---:|---|
| H1 summary saving vs repeated investigation | 49.94% | 48.78 to 51.30% | Passed 5 point gate |
| H2 summary saving vs context conclusion | 8.17% | 7.17 to 9.19% | Passed 1 point gate |
| H3 reduction in missed useful post-change opportunities, bounded vs summary | 61.47 points | 47.75 to 73.27 points | Passed 10 point gate |

Resampled 32 whole paired clusters 4000 times. Two-sided 98.33% marginal intervals using a three-question Bonferroni adjustment. Secondary saving intervals in JSON are 95%. Recipes share primitives and a host. Precision is conditional on that structure. H2 tests access to reusable numerical evidence and the ability to reprice it. The text of a rejection reason alone was not isolated. H3's silent subset cost fell from 6.874 to 5.947 s. The same strategy increased overall expenditure.

## Paid decisions

| Policy | Trials | Rejected trial s | Total replay s | Mean saving vs recompute | Mean peak payload B |
|---|---:|---:|---:|---:|---:|
| Never | 0 | 0 | 76.981 | 33.7% | 0 |
| Once per protected key / conditions | 759 | 5.485 | 73.370 | 40.9% | 466 |
| No retained evidence / recompute | 7680 | 44.726 | 124.452 | 0% | 0 |
| Last conclusion | 2219 | 3.464 | 84.895 | 27.1% | 250 |
| Conclusion + workload | 2710 | 6.064 | 88.146 | 24.8% | 378 |
| Structured summary / FIFO | 759 | 5.485 | 63.521 | 49.9% | 643 |
| Full trial pairs | 759 | 5.485 | 63.521 | 49.9% | 725 |
| Exact demand and setup | 1991 | 12.660 | 75.799 | 40.0% | 1021 |
| LRU | 748 | 5.381 | 63.400 | 50.0% | 643 |
| Four-encounter expiry | 2411 | 14.912 | 73.599 | 41.3% | 644 |
| Eight-encounter refresh | 1402 | 9.070 | 64.933 | 48.3% | 644 |

All retained variants share four slots and 4096 encoded record bytes. Coarse memories can veto spending but cannot authorise a positive action with unknown context. They must recheck positives. Once and conditions, and FIFO and summary, are equivalent controls. The slight LRU advantage is descriptive. Summary yielded 6921 hits, 247 evictions and 8.023 s of paid investigation. Its median decision and memory time was 12.4 microseconds per sequence including a median 4.35 microsecond in-memory restart. Storing all three pairs instead of their medians changed no decisions. The identical rule consumes only the summary. Full history may be useful for an uncertainty-aware rule that was not tested.

The comparator matters. Summary saved 60.93 s against repeated investigation, but 13.46 s against never. It still spent 14.83 s above free hindsight. Summary's fifth percentile saving vs recompute was 22.70%, worst +7.75%. A conditions-only conclusion lost up to 84.9% against recompute. Even summary chose a costlier eligible action 383 times and missed 371 profitable opportunities. These are economic errors, not invalid executions. After a silent reversal summary spent 9.524 s against 6.729 for never. Bounded spent 7.014. Summary selected a useful alternative after onset in only 5/32 silent-improvement sequences, including cases where it was already active. Bounded reached 32/32 with mean delay 2.97 encounters. The artificial schedules intentionally concentrate severe changes and costly trials. Do not infer deployment frequencies.

## Physical validation and scaling

Separate study after primary analysis. Real CPU service, no cost multipliers, 24 sessions per policy of 16 encounters with four requests each. Each decision replays the current prefix through the worker and pays IPC. Only initial timings are reused by summary. Stable repeated service favours retention. Results include choices made from actual noisy trials. They are not paused simulations of the changing lifetimes.

| Arm | Wall s | CPU s | Package J on 7 matched sessions |
|---|---:|---:|---:|
| Never | 2.564 | 2.547 | 37.81 |
| Recompute | 5.313 | 5.172 | 85.45 |
| Summary | 2.180 | 2.219 | 36.82 |

Only seven of 24 sets had all three valid >=100 ms energy windows. Treat the difference against never as unresolved. The original physical controller windows in the JSON measure worker overhead only, excluding service. E1 gross RAPL_Package0_PKG differences, no background subtraction. Intel Core Ultra 9 275HX, Windows 11 build 26300 Balanced, 24 cores/threads, about 31.4 GiB visible RAM, rustc 1.100.1 release, Python 3.12 M4 environment. Temperature, AC state and throttling unavailable.

| Synthetic entries | Snapshot bytes | Live heap B | Lookup ns | Checked ns | Save ms | Recover ms |
|---:|---:|---:|---:|---:|---:|---:|
| 10 | 2806 | 4200 | 18.2 | 35.4 | 7.94 | 7.63 |
| 100 | 27245 | 65178 | 29.9 | 42.8 | 8.02 | 9.92 |
| 1000 | 274299 | 633002 | 71.7 | 85.6 | 8.96 | 10.26 |
| 10000 | 2771803 | 6331930 | 90.1 | 104.4 | 16.70 | 18.80 |
| 100000 | 28016807 | 64062042 | 133.3 | 184.7 | 102.28 | 162.36 |

One million repeated indexed lookups per level over up to 1000 query keys, zero or one candidate. No false matches among 1000 wrong revisions and 1000 missing keys per level. Separate counting allocator observed zero allocations for 1000 checked reads at each level. At 100k, record construction took 23.36 ms, writes 84.74 ms, snapshot encoding 55.75 ms and one deletion 2.25 ms. The synthetic run allocated 141.58 MB cumulatively. Peak worker set reached 225.83 MB during snapshot and recovery. The aggregate 850.6 ms physical cell used 35.65 J. It combines all phases and cannot price a single read. Invalidating descendants scans the population and can require several passes. Cold file access includes OS caching. This is an index test with simple distractors, not 100k real learned episodes.

## Checks and reproduction

The separate [Python audit](../experiments/r1_audit.py) reconstructed every one of 99,840 actions, charges, eligibility, key matching, expiry, eviction and totals from raw records. No protected discrepancy. The same author wrote both implementations. No external peer review. Run IDs are local. The optional live script writes the latest live sample for that directory.

~~~powershell
cargo build --release
target/release/ami r1 pilot
target/release/ami r1 run 2
target/release/ami r1 review 2
target/release/ami r1 trace 2 2 summary
target/release/ami r1 trace 2 6 bounded
target/release/r1-alloc
target/m4-env/Scripts/python.exe experiments/r1_live.py 2
target/m4-env/Scripts/python.exe experiments/r1_audit.py 2
~~~

Ran these studies under run 1. The last argument to trace is a policy. Sequence index is 10 times cluster plus scenario in generator order. Trace reconstructs the source epoch and original paid evidence for explanation. The evaluator can show details absent from a conclusion-only memory. It never sends these details to the online rule. See [contracts](retention.md) and [external baseline](b1-review.md).

Verified cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (106), cargo build --release, target/m4-env/Scripts/python.exe -m unittest discover -s perception (8), experiments/a2_audit.py 1 with the same interpreter (162), uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments (64). Release ami list, plan and run fixtures/converted.json, run frame-mismatch and time-mismatch with expected refusals, bench --iterations 100000 (7.01/82.01/97.48 ns preconstructed inline/reused/replanned), e4 invest 2 and e41 review 1. No historical full campaigns rerun.
