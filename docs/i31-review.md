# I3.1 | When is another observation worth obtaining?

**Known reference tests corrected every identifiable shift in this controlled model. They could not protect against an invisible change after testing.** Choosing tests reduced visual costs at matched quality. For cheap measurements the controller cost more than obtaining both references. A short authored rule reproduced every active decision's delivered result.

[Registration](i31-protocol.md) · [Measurements and intervals](i31-results.json) · [Exploratory retrieval](i31-return.json) · [Exhibition trace](i31-gallery/compass-1-trace.json)

## Fourth Nodian exhibition | Compass roses

![Same eight-point design under normal rendering, corrected displacement and channel reversal, then an unannounced change with cold misplaced centres](i31-gallery/observed.png)

Left to right, the same intention under clean conditions, after compensating for an observed 12-pixel right shift and red/blue reversal, and after an unobservable delivery-time change. The reference marker and colour patch led to a leftward adjustment and cool source ink in the middle. The warm, centred cores passed. The last panel failed. The consumer requires warm features at the requested locations. Background fidelity is outside this goal.

Open the editable [clean](i31-gallery/compass-1-clean.svg), [compensated](i31-gallery/compass-1-shift.svg), [hidden change](i31-gallery/compass-1-hidden.svg) and [translation-tolerant](i31-gallery/compass-1-relative.svg) inputs. The SVGs record what AMI submitted. The documentation sheets concatenate actual synthetic consumer pixels, so the middle SVG looks different when opened directly.

![Five, eight and ten point compensated compass roses](i31-gallery/orders.png)

[Five points](i31-gallery/compass-1-order-5.svg) · [Eight](i31-gallery/compass-1-order-8.svg) · [Ten](i31-gallery/compass-1-order-10.svg) · [Marker](i31-gallery/compass-1-marker.svg) · [Patch](i31-gallery/compass-1-patch.svg)

## What was tested

Base 6d058da, implementation a468094, [freeze 29bc3f4](i31-protocol.md) after two development pilots, then calibration and run 1. No historical panel served as fresh evidence. The task interface supplies intention, dimensional unit and tolerance, public declarations if available and a reference callback. A measurement history of 100 synthetic samples plus six pseudocounts placed .8585 mass on nominal operation. It is deliberately misleading on the balanced challenge panel.

Three offsets (0, 6, 12) and two transfer modes give six hypotheses. They correspond to translation and channel order for artwork, offset and gain for typed measurements. The numerical experiment fixes the observed raw values across matched worlds and varies the underlying reference interpretation. The agent only sees those raw values. The artwork uses an independently checked radial construction. Warm-contour locations have one pixel tolerance on absolute tasks and 14 on tolerant tasks. Typed tasks require an absolute value or difference within .01 in mm, ms or g. A zero reference measures bias, a pair of known quantities measures gain while cancelling bias, and an irrelevant callback gives zero. The visual counterparts measure a white marker centroid and a red patch. A blank costs nearly nothing and is a negative control.

The controller predicts test responses for each remaining hypothesis. It compares the probability mass of the best current answer with the expected best mass after observing each possible response. It chooses the greatest increase, filters candidates and stops when answers agree or no useful test remains. Confidence is conditional answer mass. Contradictions outside all hypotheses result in refusal. The .06 cost threshold is a minimum improvement in probability, not a measured price. A separate cautious arm abstains on warned unstable tasks or confidence below .95. Neither policy has a learned world model.

This combines A4.1 goal agreement, I3's separation of observation and prediction, O1's sealed publication, OpenCV perception and E-series metering. It composes a sequence from authored diagnostic primitives. It does not invent arbitrary experiments. The domains share exactly the same hidden structure. Cross-domain execution demonstrates reuse of the algorithm, with no evidence of spontaneous transfer between unrelated physical systems.

## Confirmatory review

32 independent seed blocks, two task types × nine conditions × two domains. Each arm saw 576 tasks per domain. Identifiable shifts are offset alone, gain or colour reversal alone and both. The other conditions are clean, hidden shock, novel transformation, announced offset and a warned pair with or without later shock. The same tasks recur across conditions and policies. Repetitions and domain copies do not create independent units. No post-delivery retries, so first and final success coincide.

| Registered contrast | Effect | Simultaneous 98.33% interval |
|---|---:|---:|
| Art, passive minus active Brier on 192 shifts | .64339 | .64339–.64339 |
| Measurement, same contrast | .64339 | .64339–.64339 |
| Best single versus random informative reference | +16.15 points | +9.38 to +22.92 |

All three exceed the five-point practical gates and adjusted lower bounds. Bootstrap resampled complete blocks 5,000 times with seed 311. The first two intervals collapse because the exact response equations and balanced design produced identical differences in every block. They give no precision guarantee beyond this construction. Calibration-history uncertainty is excluded. The two domains produced identical primary outcomes by design.

* **Calibration.** In each domain passive achieved 32/192 and active 192/192. Every decision was above the .8 threshold. High-confidence failures fell from 160 to zero, down 83.33 points. The active controller used 288 probes, with 130.84 bits of modelled answer entropy reduction, about .454 bits per probe. It isolated the exact state on 96 absolute tasks. On the other 96 it retained three offsets and still answered correctly.
* **Matched budget.** One selected reference succeeded on 128/192 versus 97/192 for random in each domain. The paired 95% interval for improvement was 10.94–21.88 points. This comparison matches reference counts. Different reference implementations have different costs. The span-only control achieved 114/192. The selected reference solved 96/96 relative and 32/96 absolute cases. The single-test advantage is attributable to known dependencies and this particular prior.
* **Identifiability.** The separate audit compared 2,560 pairs across methods, tasks, domains and blocks. Accessible evidence, test choices, confidence and actions matched within every pair. The active policy always chose the clean answer for the unannounced hidden twin, failing 64/64 hidden tasks per domain. Warned and unwarned pairs have the same fundamental ambiguity within each pair. A deterministic action satisfying one cannot satisfy both here. Abstaining on both avoids an incorrect acceptance but also discards a correct answer. Hindsight with the actual delivered state could compensate for all in-catalogue shifts. No preflight policy can identify the future shock from these responses.
* **Novel conditions.** Swapped colour plus 64-pixel resampling retained sufficient visual structure for active success on 64/64. The response vocabulary could not identify resampling itself. A third measurement scale contradicted the catalogue, causing 64/64 refusals. An exact answer from a wider arithmetic model was feasible. The refusal reflects limited representation.

### What failed across the whole panel

| Policy | Art verified / accepted | Measurement verified / accepted | Probes art / measurement |
|---|---:|---:|---:|
| Passive | 196/576 | 196/576 | 0 / 0 |
| Irrelevant reference | 196/576 | 196/576 | 576 / 576 |
| Random informative | 338/576 | 274/543 | 576 / 576 |
| Span only | 370/576 | 306/512 | 576 / 576 |
| Selected single | 384/576 | 320/544 | 576 / 576 |
| Fixed two | 448/576 | 384/512 | 1,152 / 1,152 |
| Full including blank | 448/576 | 384/512 | 1,728 / 1,664 |
| Active | 448/576 | 384/512 | 832 / 832 |
| Minimum gain .06 | 416/576 | 352/512 | 672 / 672 |
| Cautious | 384/448 | 320/384 | 832 / 832 |

Each denominator is accepted decisions out of 576 scheduled. Subtract successful from accepted for errors. At full visual coverage the active policy improved Brier from .4963 to .2222. In measurement the accepted-only score fell to .2500 at 88.9% coverage. Five-bin absolute calibration error fell from .5514 to .2222 and .2500. **Log loss worsened from 1.400 to 3.070 and 3.454**, clipped at one part per million. Every active error was a confident error. Once all modelled answers agreed the conditional estimate became one. This silently excluded downstream change from the probability model. The most important negative result is failure to distinguish knowledge of the current channel from persistence until delivery.

## Economics

Windows 11, Core Ultra 9 275HX, release Rust interface, local M4 Python and resvg-py 0.6.0. Direct M4 runner, random arm order per block. Measured windows include failed attempts, filtering, rendering or arithmetic, record construction and in-memory verification. The meter uses gross CPU package energy. No GPU, battery or whole-machine inference. Numerical windows repeat 20 times and normalise totals. Only one repetition supplies task statistics. Process peak 83.58 MB, development Python traced peak 1.42 MB. Prior acquisition took 99.2 microseconds with unresolved CPU time and energy. Checkpointing, audit, startup, separate readback controls and developmental runs are outside these operational windows.

| Domain and method | Wall s | CPU s | Package J | J per success |
|---|---:|---:|---:|---:|
| Art passive | 3.660 | 3.859 | 129.72 | .662 |
| Art fixed two | 5.579 | 5.906 | 221.30 | .494 |
| Art full | 5.558 | 5.953 | 202.01 | .451 |
| Art active | 4.937 | 5.328 | 177.84 | .397 |
| Measurement passive | .0136 | .0258 | .389 | .00199 |
| Measurement fixed two | .0144 | .0242 | .551 | .00143 |
| Measurement full | .0151 | .0234 | .504 | .00131 |
| Measurement active | .0289 | .0367 | .999 | .00260 |

Active avoided 27.8% of fixed informative tests. Against full including the blank it avoided 51.9% visual and 50% numerical probes. Dropping the blank alone provides no meaningful cost model. At matched outcomes, active visual execution saved 11.5% wall versus fixed two. Numerical execution took about twice as long as fixed two. Active controller timing was 45.06 ms visual and 20.72 ms numerical versus 29.46 and 7.24 ms fixed. The 320 avoided probes must save roughly 49 or 42 microseconds each respectively to pay the measured extra controller time alone. Active measured probe costs averaged about 1,514 and .34 microseconds. Numerical substage figures use the last repetition. Background load, counter granularity and one-machine scheduling preclude precise energy generalisation.

An exploratory direct dependency lookup obtained only the necessary references and reproduced every active output or refusal. Numerical wall was .00333 s, with only eight valid energy windows, so energy is unavailable. Visual wall was 6.36 s and package 212.24 J in a separate unpaired timing pass. This proves the richer controller unnecessary for binary quality on this exact catalogue. It does not prove a general timing advantage for either implementation.

## Environmental memory

Each domain had 32 sequences of 15 ticks. The first four were stable. A persistent change at tick 4 lasted four ticks. The original state returned at 8, followed by a two-step bias ramp, another return and a delivery-only shock. No evaluator label informs the controller. The reactive arm uses an additional alternating post-task reference to trigger reassessment at the next tick.

| Policy | Verified /480 | Errors in abrupt window /128 | Ticks to recovery | Stable repeat probes | Return successes /96 |
|---|---:|---:|---:|---:|---:|
| Fresh | 448 | 0 | 0 | 192 | 96 |
| Permanent | 256 | 128 | ≥4 censored | 0 | 96 |
| Three-tick expiry | 288 | 64 | 2 | 64 | 64 |
| Reactive | 320 | 32 | 1 | 96 | 64 |

Counts apply separately to both domains. Delay is operational recovery. The sentinel first signalled at tick 4. Fresh acquired immediately. Periodic refreshed at 6. Permanent never detected the change. Stable repeat opportunities were 96 tasks after initial acquisition. Corresponding probe rates were 2, 0, .67 and 1. The stable period does not establish that a controller could have known future stability.

On return, fresh spent 192 probes against zero for permanent. Visual reference and lookup stages took 324.55 versus .092 ms and measurement .119 versus .022 ms. This cheap coincidence concealed permanent failure throughout the earlier abrupt interval. Retained snapshots occupied up to 117 encoded bytes. An [exploratory bank](i31-return.json) instead used a fresh offset or span as a retrieval key. Both recovered 96/96 returned tasks but achieved only 416/480 and 384/480 overall, respectively. Matching a single feature can retrieve a wrong setting. No policy achieved fresh quality more cheaply over the complete registered sequence.

## Developmental probe

Two initial histories summarised 40 seeded event draws with probabilities .01 or .75. Both used the same .06 gain threshold and 12 matched subsequent tasks per block. Only an acquired reference could update the estimated event frequency. Stable history investigated zero times, remained at .965 mean confidence and succeeded on 252/384. Volatile history used 768 probes, rose from .282 mean initial confidence over the first four to .338 over the last four and achieved 384/384. Both acted throughout. Restoring stable counts reproduced every stable trajectory. These counts are duplicated across equivalent domains. The contrast demonstrates a selective evidence problem. A confident policy acquired no corrective evidence. The volatile policy continued checking. The experiment manipulated event statistics directly, with no evidence of persistent traits under matched subsequent information.

## Decision

**Replicate I3.1 before I5.** Use noisy references, independently timed disturbances and at least one domain with different latent dependencies. Add an explicit probability of change between probe and commitment. Compare direct lookup, random and active probing at matched time as well as matched count. Keep I3.2 proposed. A useful next developmental test supplies identical forced disconfirming observations to each history and checks whether differences survive. No production policy was promoted.

## Reproduce

Use the [O1 setup](o1-review.md). Historical run 1 is immutable and resumes by key. Use fresh names for new studies. Public gallery checking needs no private data. Trace commands load the saved calibration prior. Measurement example 76 and 154 ms initially suggests a difference of 78 ms. A span reference shows twofold gain, yielding 39 ms while all three offsets remain possible.

```powershell
target/m4-env/Scripts/python.exe experiments/check_compass.py
target/release/ami environment pilot 2
target/release/ami environment run 1
target/release/ami environment review 1
target/m4-env/Scripts/python.exe experiments/audit_env.py 1
target/m4-env/Scripts/python.exe experiments/env_shortcut.py
target/m4-env/Scripts/python.exe experiments/env_return.py
target/release/ami environment trace measure relative
target/release/ami environment investigate art shift
target/release/ami environment trace art hidden
target/release/ami environment gallery 2
```

Use assertions. The run key is f0a2b6b9b23cae440e5bbe20aa869e4d338d56c01c573e4824b5ed882880954b. Release review reproduced the aggregate exactly. Audit checked 192 persisted controls against their in-memory bytes and verdicts plus independent centre or numerical tests. The gallery checker reproduced nine passive vectors and two observed sheets. The renderer is shared. This is separate software verification by the same research effort.

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (120), cargo build --release, ami list, plan, converted run, expected frame and time refusals and bench --iterations 100000. Median ns per pair 262.77 inline, 300.33 reused, 324.75 planned, preconstructed 13.43/57.41/81.55. Perception passed 10. Isolated Python 3.12 NumPy 2.3.5 discovery found 113 with 13 optional skips. M4 ran all 16 environment, calibration, imagination and O1 tests. O1, I1 and I3 reviews, audit_i12, audit_i34, audit_o1, check_studio, check_garden, a2_audit, r1_audit, audit_e41, a3_audit, m5_audit, a4_audit, a41_audit, e42_audit, l_audit, l_verify, l21_audit and l23_audit passed on historical evidence. The scene and image each returned 2 and the panel returned 19400 milli-degrees.
