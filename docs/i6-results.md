# Round 038 · Finding an exception and explaining it

[Registration](i6-protocol.md) · [Addendum](i6-addendum.md) ·
[Engineering review](round038.md) · [Reproduction](i6.md)

The operator completed I6/1 Comprehensive, 128 primary and 128 confirmation
blocks. The last block finished at 286.6 seconds. Resume reported successful
verification including replay. This review checked the saved summary digest
against the completion seal and used compact aggregates without rerunning
the examination. Both panels are retired.

## Registered decisions

Intervals below use the registered simultaneous paired block procedure.
Differences and relative time savings are expressed in percentage points
and percent respectively. The heavy service gate passed on both panels.

| Test | Primary [interval] | Confirmation [interval] | Decision |
|---|---:|---:|---|
| H1 direct vs passive | +98.93 [98.05, 99.71] | +99.12 [98.14, 99.80] | Pass |
| H2 accessible vs disagreement | +3.26 [2.12, 4.41] | +2.66 [1.50, 3.83] | Inconclusive at +3 |
| H3 irrelevant-only vs disagreement | −84.28 [−87.30, −81.25] | −85.25 [−88.38, −81.93] | Inferior |
| H4 loss under rare-directed errors | 11.85 [10.71, 13.05] | 10.77 [9.51, 11.92] | Pass |
| H5 sensor vs self | +82.64 [81.84, 83.48] | +82.36 [81.58, 83.14] | Pass |
| H6 cold time saving | −1.38% [−4.25, 1.29] | −3.15% [−6.26, 0.002] | Equivalent within ±10% |

## Forecasts and denominators

| Measure | Primary | Confirmation |
|---|---:|---:|
| F01 passive D | 11/1024 | 9/1024 |
| F02 random D | 990/1024 | 1000/1024 |
| F03 disagreement D | 1022/1024 | 1018/1024 |
| F04 AMI D | 1024/1024 | 1024/1024 |
| F05 direct advantage | 0.195 pp | 0.586 pp |
| F06 grid budget reduction | 99.22% | 99.22% |
| F07 accessible advantage | 3.26 pp | 2.66 pp |
| F08 loss from D to three-way | 95.51 pp | 94.14 pp |
| F09 clean incorrect revision | 0/512 | 0/512 |
| F10 forecast loss | 11.85 pp | 10.77 pp |
| F11 independent observation gain | 82.64 pp | 82.36 pp |
| F12 cold time saving | −1.38% | −3.15% |

D combines P1 and P6 at passive prevalence 1/1000. With 64 draws,
passive sampling yielded 71 and 58 encounters. All were recognized,
triggered expansion and produced a candidate. Only 11/71 and 9/58
passed validation and the test, about 15.5% conditional recovery on
each panel. In Night all encountered cases passed. The two grammars
and checks differ. This comparison cannot isolate a causal change.
I6 freezes the first survivor in enumeration order. A single positive
can support many conjunctions. Which failures would a different tie
breaker repair? That requires a separately registered investigation.

Irrelevant-only probes encountered 849 and 848 cases yet recovered
159 and 145. The first grid crossing of 50% recovery occurred at 16
AMI versus 2048 passive acquisition slots in both panels, with no
censored resamples. This 128-fold budget ratio excludes the fixed 48
checks and does not measure wall time or average stopping time.

## Where the policies differ

On the ten accessible mechanisms AMI recovered 82.64% and 82.36%
versus disagreement at 79.38% and 79.71%. The comparator led the
conventional field on both panels. Selected descriptive breakdown
below, each entry AMI / disagreement verified counts out of 512.
These are exploratory contrasts without additional testing.

| Mechanism | Primary | Confirmation |
|---|---:|---:|
| P2 two-way interaction | 192 / 225 | 166 / 231 |
| P3 three-way interaction | 23 / 28 | 30 / 33 |
| P4 narrow boundary | 476 / 344 | 472 / 351 |
| P10 sequence | 478 / 407 | 486 / 414 |
| P13 linked cycle | 247 / 162 | 230 / 140 |
| P14 linked sequence | 223 / 58 | 203 / 61 |

P13 and P14 are outside F07. For P3 AMI encountered just 24 and 34
exceptions, then verified 23 and 30. Here opportunity remains the main
constraint. In the separate numerical supplement directed investigation
trailed random on bed area, tied on graph and meter and led on pulses.
No general structural superiority follows.

At matched 95% candidate accuracy, concentrating errors on rare cases
damaged recovery on both panels. These are controlled masks. In the
self-labelled control a mismatch cannot initiate expansion, so the
zero floor follows from the design. H5 measures the available gain in
this loop. Clean deterministic F09 is likewise a control. Neither
establishes reliability under arbitrary noise.

AMI used 27.82 and 28.03 acquisitions on average versus 30.96 and 31.18.
Strict priced recovery was 29.63% vs 25.39% and 29.92% vs 26.29%.
Cold heavy batches took 13.841 vs 13.652 ms and 14.200 vs 13.767 ms.
Removing any one block left negative savings (primary −1.57 to −1.12%,
confirmation −3.51 to −2.88%). No physical speedup or energy claim.

## Disposition

Codex reviewed the operator's synthetic aggregates under the original
input record and addendum. No new inputs, fitting, teaching or external
release. Keep blocks, traces, identifiers and machine receipts private.
Original aggregate observations only under project terms. Preserve the
registered outcomes and any future follow-ups separately. A useful new
control would hold the first contradiction fixed and compare further
random questions, deliberate variations of that witness and a simpler
rule ordering. No operational change follows.