# I3.1b | When should AMI question a confident answer?

**Keep a route to new evidence. A regular check is a strong baseline.** Adding occasional probes to a controller that otherwise waits for contradictory readings raised success by 14.29 percentage points. At the same 5% budget, periodic checks beat random checks by 5.74 points. The benefit of extra observations therefore does not establish a benefit from randomness itself.

[Registration](i31b-protocol.md) · [Aggregate data and intervals](i31b-results.json) · [Six submitted vectors and observed views](i31b-gallery/) · [Longitudinal trace](i31b-gallery/season-1-trace.json)

## The fifth exhibition | A season of doubt

![Four observed frames showing correct warm markers, stale cool markers, corrected markers and a later false revision](i31b-gallery/sequence.png)

The observed frames are [initial](i31b-gallery/season-1-initial.svg), [obsolete](i31b-gallery/season-1-obsolete.svg), [recovered](i31b-gallery/season-1-recovered.svg) and [misled](i31b-gallery/season-1-misled.svg). The links open the submitted vectors before the viewing channel acts. At tick 92 another nominal reading increased reported confidence from about .50 to .86. At 134 the channel suddenly reversed red and blue, shifted the right half and reduced resolution. No signal announced this change. At 162 two matching readings triggered compensation after 28 stale ticks. At 254 two conflicting readings tied. The vote took the first, produced a confident wrong revision and corrected it one tick later. This was a real policy failure on a synthetic demonstration trajectory. The trace includes lab-only fields for retrospective interpretation.

![A separate ornamental variant before distortion, during a change, and after local compensation](i31b-gallery/ornament.png)

The seeded [ornamental original](i31b-gallery/season-1-ornament-0.svg) and [adaptation](i31b-gallery/season-1-ornament-3.svg) illustrate the same effect outside the scored curriculum. The contact sheets concatenate observed pixels without retouching. A preserved marker goal does not imply unchanged background, stroke or decorative detail.

## Design and limitations

Base d452997 contains I3.1. Reviewed PR 29 separately at a481162. The research branch leaves it unmerged. Applied the I3.1 lesson about hidden shocks and PR 29's separation of seeded variation from empirical confidence. Development moved the eight markers clear of a distortion boundary and increased physical timing repetitions after counter dropouts. Code c2b77d2, independent freeze 4836a72, then calibration and evaluation. No protected outcome tuning. Seeds and exact comparisons are in the registration.

There are 16 balanced blocks, two domains, eight regimes and 512 correlated ticks per trajectory. Each policy acts 131,072 times across 256 trajectories. The informative panel includes abrupt, drift, recurring, volatile and intermittent conditions, 40,960 decisions per domain. Stable, persistently biased and delivery-only conditions provide separate controls. The synthetic driver precomputes independent task, observation, transition and delivery randomness. Changing policy cannot consume the world's next draw. Random schedules sample exactly the prescribed count without replacement. The smallest matched rate is five probes per 512 ticks. No inference about sub-percent exploration.

* **Art** uses a finite four-mode channel. The diagnostic has white and coloured markers. The consumer measures warm component centres independently. A high-resolution mode and a right-side displacement coupled to downsampling interact with colour reversal. All 16 action/view combinations were rasterised and checked. Main replay caches this exact map. In the additional physical control we rerendered patches and final drawings. Corruption still comes from the synthetic tape.
* **Measurement** uses a continuous scalar drift process linking bias and gain, quantised output, high-end saturation, heteroscedastic noise on reference quantities 0, 40 and 90 and three goals. Absolute tolerance is two, difference tolerance 1.5 and threshold 42. Low and middle references remain useful when the high one saturates. The median inverse discards saturated high readings. The numerical task readings include quantisation and clipping. Reference noise is separate.
* Both domains use missing clusters, shared bias in 16-tick stretches, occasional outliers, abrupt reversals, stable and varying volatility and independent last-moment shocks. One cluster has up to three replicates. Repeats contribute one update. The controller sees task type and requested readings. Evaluator labels, transitions and shocks remain outside. There is one action per tick, no online retries or abstentions. Risk/coverage results are hypothetical refusals. No graph domain was added.

The default adaptive rule estimates the frequency of disagreeing observations per elapsed tick with .98 decay and regularisation. It requests evidence when estimated change risk reaches .32 or an independent 2% lottery fires. A task-weighted variant downweights relative and threshold decisions. The confidence-only baseline trusts its last estimate unless its acquired replicates disagree. Its name refers to this agreement rule, not a threshold on the separately scored probability. A missing initial cluster triggers a retry. The floor arm adds the lottery to this baseline. No oracle failure feedback was available. A five-estimate trail supports smoothing and a separate arm asks for corroboration of contradictions. The disagreement statistic is a proxy, not an unbiased transition rate. Its reciprocal is not an established lifetime.

## Primary outcomes

Paired percentile bootstrap resampled 16 whole balanced blocks 5,000 times. All registered practical margins passed with familywise Bonferroni adjustment. Intervals condition on the fixed calibration split and implemented processes.

| Informative panel, both domains | Estimate | Simultaneous 98.33% interval |
|---|---:|---:|
| Adaptive minus never, success points | +36.96 | +35.81 to +38.05 |
| Conditional certainty minus persistence, log loss in nats | +2.344 | +2.259 to +2.429 |
| Exploration floor minus disagreement only, success points | +14.29 | +12.85 to +15.82 |

| Policy | Art successes / probes | Measurement successes / probes | Median abrupt delay, art / measurement |
|---|---:|---:|---:|
| Never | 14,383 / 0 | 20,407 / 0 | censored |
| Disagreement only | 13,942 / 90 | 20,612 / 98 | censored |
| With 2% floor | 20,731 / 1,073 | 25,533 / 1,033 | 44.5 / 37 |
| Random 5% | 25,203 / 2,080 | 28,207 / 2,080 | 25.5 / 10 |
| Periodic 5% | 27,517 / 2,080 | 30,597 / 2,080 | 7.5 / 11 |
| Periodic 10% | 31,281 / 4,080 | 33,470 / 4,080 | 7 / 7.5 |
| Adaptive | 31,319 / 3,976 | 33,746 / 3,980 | 10.5 / 11 |
| Task-weighted | 31,319 / 3,976 | 33,421 / 3,311 | 10.5 / 17.5 |
| Always, first reading | 35,495 / 40,960 | 37,509 / 40,960 | 0 / 0 |
| Always, cluster | 36,772 / 40,960 | 37,924 / 40,960 | 0 / 0 |

Delay counts ticks until the first correct latent estimate after the abrupt transition. All 16 disagreement-only trajectories in each domain were censored. Numeric correctness here means latent error below .35, distinct from getting a threshold answer right by chance. Median longest runs of wrong task outcomes under adaptive acquisition were 20 and 7.5 ticks. Random minus periodic at equal 5% count was −5.74 points (95% −6.62 to −4.92). Periodic 10% came close to adaptive quality and recovered faster in these abrupt episodes. An exploration floor protects against silence. It does not ensure fast recovery.

For adaptive versus 10% periodic, art drift successes were 6,252 versus 5,563 per 8,192 and recurrence was 6,288 versus 6,762. Measurement drift was 6,902 versus 6,147 and recurrence 6,791 versus 6,966. On the stable control, disagreement-only won 8,003 art and 8,032 numerical decisions, ahead of adaptive's 7,668 and 7,683. Fresh readings can introduce errors. Simple smoothing every five ticks also hurt compared with unsmoothed five-tick refresh on the informative panel (27,634 vs 34,089 and 31,726 vs 36,008). Confirming changes improved art only slightly over age expiry (27,648 vs 27,378) and worsened measurement (30,476 vs 30,770).

## Calibration and uncertainty

Same adaptive actions for every confidence rule. The old convention assigns certainty after an acquired cluster and .85849 before. This adapts the I3.1 certainty convention to new channels. It does not transfer the original six-state solver. Age reliability was learned on separate periodic calibration runs with Laplace smoothing. The final forecast blends 75% age-bin frequency and 25% bounded survival proxy. Log loss clips probabilities at one part per million.

| Forecast | Art log loss | Measurement log loss | Art Brier | Measurement Brier |
|---|---:|---:|---:|---:|
| Conditional certainty | 3.252 | 2.433 | .235 | .176 |
| Cap .95 | .744 | .570 | .214 | .161 |
| Empirical fresh rate | .560 | .471 | .184 | .147 |
| Empirical age | .554 | .466 | .185 | .147 |
| Blended persistence | .538 | .460 | .178 | .144 |

Most of the gain came from abandoning certainty. The learned component added much less. Calibration age-bin success fell from .831 fresh to .579 beyond 20 ticks for art and .861 to .574 for measurement. Old beliefs sometimes survived unchanged. Fresh readings were sometimes already invalid. Five-bin absolute calibration error for the blend was .042 and .013. At .8, art accepted 10,901 with 1,434 failures and rejected 21,852 successes. Measurement accepted 19,354 with 2,345 failures and rejected 16,737 successes. These are expensive coverage losses.

On biased trajectories three apparently agreeing readings accompanied only 209/444 art and 190/265 numerical successes among adaptive probes. Artificially cubing the odds as if these were independent raised art mean confidence from .861 to .996 and log loss from 1.114 to 2.895. Measurement rose from .884 to .997 and .697 to 1.723. This is a dependence sensitivity test, not a fitted Bayesian posterior. Corroboration within a faulty source can reproduce the same mistake.

Delivery-only shocks occurred 1,916/8,192 and 1,851/8,192 times. Mean art forecasts were .687 with shocks and .688 without. Numerical forecasts were .760 in both groups. Only 133 and 617 shocked tasks succeeded. The change model did not identify impending shocks or learn their frequency separately from other error sources. On this subset the simple fresh-rate predictor beat the blend for numerical log loss (.486 vs .514). A controlled lack of advance information sets a limit on the question we can answer.

## Costs and sensitivity

Windows 11, Core Ultra 9 275HX, M4 Python 3.12, resvg-py 0.6.0 and release CLI. Gross package windows exclude whole-machine and GPU cost. Precomputed online replay covers generation of schedules, decoding, updates, confidence, scoring and action digest, normalised over five passes. Environment generation, raw acquisition and checkpointing are outside these windows. Adaptive all-regime replay used .102 s wall, .122 CPU s and 3.17 J in art, .141 s, .163 CPU s and 3.35 J in measurement. At 10% periodic the figures were .083 s, .088 CPU s, 2.04 J and .107 s, .131 CPU s, 2.72 J. Adaptive success gains across 65,536 decisions per domain were just 292 and 135. Its decision calls alone took 47.2 and 51.1 ms versus periodic 15.3 and 15.4 ms. These ledger timers exclude schedule creation. Throughput advantages are conditional on probe cost.

Adaptive made 5,487 and 5,172 requests overall versus 6,528 periodic. Dividing extra replay time by saved requests suggests acquisition break-even around 18 and 25 microseconds per avoided request. This is an estimate at near-matched quality. Calibration acquisition and fitting windows added .175 s and 4.73 J visual and .062 s and 1.91 J numerical, including trajectory generation. A deployment must amortise those too. Peak replay working set 91.35 MB. Pilot-style traced Python high-water 291,300 bytes. Maximum encoded adaptive trail 41 and 129 bytes, excluding allocator and schedule overhead.

| Fresh visual control, 256 decisions | Probes | Correct | Wall s | CPU s | Package J | J/correct |
|---|---:|---:|---:|---:|---:|---:|
| Never | 0 | 145 | 2.280 | 2.344 | 62.87 | .434 |
| Periodic 5% | 12 | 158 | 2.570 | 2.469 | 62.14 | .393 |
| Floor | 23 | 169 | 2.436 | 2.406 | 64.63 | .382 |
| Adaptive | 31 | 194 | 2.679 | 2.703 | 65.79 | .339 |
| Always | 256 | 233 | 4.565 | 4.703 | 121.71 | .522 |

Four short volatile panels rerendered uncorrupted reference patches for the number of available replicates, consumed the original noisy tape and rendered all final outputs. Every sixteenth delivery was persisted. These are additional real computational windows at differing success levels. They do not demonstrate a universal energy optimum. All 80 persisted files were checked. No equivalent physical sensor cost is available.

Of the informative adaptive requests, 2,531/3,976 and 2,839/3,980 would already have succeeded without the immediate update. Net immediate improvements were 1,024 and 825 decisions, about .258 and .207 per probe. This is task benefit, not Shannon information. Under the registered sensitivity score of one per query plus L per error, L=1 favoured adaptive in art and task weighting in measurement. L=10 favoured 50% periodic and L=100 always probing in both. No currency or safety preference is implied.

## Exploratory developmental controls

Identical adaptive code and 512 opportunities per trajectory. Priors count 128 synthetic events under separate rates. The unrelated history is a random high event-rate control. After transplantation and restoration the corresponding actions and requests replayed exactly. Free stable-history instances asked 248 times in art and 234 in measurement, versus 2,053 and 1,939 for volatile histories per 8,192 tasks. Stable achieved 6,908 and 7,081 successes versus volatile 7,310 and 7,567. Median change delays fell from 23 and 24 ticks to 2 and 0. This is evidence-selection feedback under different initial event expectations.

Externally imposing identical evidence every ten ticks yielded identical action digests, 832 requests per domain and 7,324 and 7,540 successes for every history. **The desire to sample did not converge.** Across the last 128 ticks per episode, stable versus volatile would have requested 40 vs 1,006 visual and 35 vs 847 numerical checks. The same actions can conceal different internal policies. The initial counts still enter the decaying estimator. Equalising observations is not equivalent to resetting priors. This result does not establish personality or persistent traits.

## Decision and reproduction

Proceed to **bounded I3.2** with a factorial comparison of prior resets, equalised evidence, elapsed time versus number of updates and release from imposed schedules. Include periodic controls and test late requests after original prior weight is negligible. Full F1/F2 can proceed independently. Defer I5. The present F2 slice provides only versioned seeded role streams, bounded sampling and schedule replay. No membership system or general generative policy was added.

Use [O1 setup](o1-review.md). Public exhibition replay needs no private records. Release commands share the same M4 runner used for measurement. Use matching frozen code and keep assertions enabled. Supplemental executions use the associated main key. Preserve the exact registered commit for reproduction.

```powershell
target/m4-env/Scripts/python.exe experiments/check_seasons.py
target/release/ami environment persistence pilot 2
target/release/ami environment persistence run 1
target/release/ami environment persistence review 1
target/m4-env/Scripts/python.exe experiments/audit_b31.py 1
target/release/ami environment drift
target/release/ami environment curiosity
target/release/ami environment history
target/release/ami environment persistence gallery 2
```

Key 87d33c2c57d5f68b619432f08030d63c24ba685bf58bd4be22194763a998a7c8. The separate audit replayed five key arms, independently evaluated their answers, verified budgets, environment digests and restoration. It initially compared timing fields in restoration checks. Excluding only elapsed counters resolved that audit error. The shared simulator remains a dependency. There was no external peer replication.

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (120), cargo build --release, list, plan, converted run, expected frame/time failures and bench --iterations 100000. Median ns per pair 261.28 inline, 295.27 reused, 310.79 planned and 12.60/76.39/89.96 preconstructed. Perception passed 10. Isolated Python 3.12 NumPy 2.3.5 discovery found 118 with 18 optional skips. M4 ran all 21 tests across persistence, environment, calibration, imagination and O1. O1, I1, I3 and I3.1 reviews, audit_i12, audit_i34, audit_o1, audit_env, audit_b31, check_studio, check_garden, check_compass, check_seasons and historical A2, R1, E4.1, A3, M5, A4, A4.1, E4.2, L, L2.1 and L2.2/L3 audits passed. Release aggregate matched direct review byte for byte. Optional Ruff F checks flagged one unused local initialiser named errors in the frozen runner. Kept its source digest intact.
