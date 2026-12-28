# When should the Nodians trust a preview?

**Experience improved average probability estimates. A change of viewing conditions defeated the confidence threshold.** Under familiar viewing conditions all 26 high-confidence first proposals succeeded. Under hidden shift only 7 of 23 succeeded, at the same average predicted probability of 95.8%. Keep the independent consumer. Test uncertainty about the delivery environment before proceeding to I5.

[Registration](i34-protocol.md) · [Measurements and bootstrap intervals](i34-results.json) · [Exhibition trace](i34-gallery/garden-1-record.json)

## Third Nodian exhibition

| Botanical recursion | Reef | Woven rosette |
|---|---|---|
| ![Three branching stems with red and blue flowers](i34-gallery/garden-1-botanical.svg) | ![A field of rippled fivefold rosettes](i34-gallery/garden-1-reef.svg) | ![Six twisting rings of coloured diamonds](i34-gallery/garden-1-tapestry.svg) |

Three independent ornamental demonstrations use recursive branching, modulated polar curves and nested rotations. They lie outside the calibrated task. The botanical design extends slightly past the side edges. No manual retouching or generative model was used. Ink, replay and constraint checks establish reproducibility within their respective scopes. No aesthetic judgment is inferred.

| Rejected preview | Selected sixth proposal | Controlled overprint | Revised layer order |
|---|---|---|---|
| ![First proposal](i34-gallery/garden-1-option-0.svg) | ![Eleven gold centres](i34-gallery/garden-1-option-5.svg) | ![Strokes obscure centres](i34-gallery/garden-1-over.svg) | ![Centres restored above strokes](i34-gallery/garden-1-under.svg) |

The vine goal requires 11 separate warm cores of radius at least six. The controller simulated six alternatives and stopped at 0.95784 confidence. Only the sixth passed the independent consumer. The other exports are [two](i34-gallery/garden-1-option-1.svg), [three](i34-gallery/garden-1-option-2.svg), [four](i34-gallery/garden-1-option-3.svg) and [five](i34-gallery/garden-1-option-4.svg). In a separate controlled demonstration the publisher placed thick strokes over the cores, inspected the result and moved them beneath the cells. The trace preserves both verdicts and candidate costs. These exports are explicitly authorised illustrations. No gallery cases count toward the study.

## Design and evidence

Base f16448f includes PR 26. Development pilot 1 preceded [registration 1ca17e6](i34-protocol.md). The original I1/I2 rule was copied before evaluation and regression tested against i_probe.analytic on 30 seeds. It chooses the first adequately sized foreground gold or red core, falling back to candidate zero. The prospective stronger rule ranks eligibility, protected layer order, radius margin and thinner strokes lexicographically. Neither uses labels or previews.

The calibration set contains 160 different roots and 33 successful persisted first proposals. Training sees plain and wave tasks at native and known half resolution. The 384 evaluation briefs comprise 32 balanced blocks of 12 with four designs and three views. Familiar means plain layouts with new seeds. Two held-out combinations add winding vine and interlocking knot overprints to I1 layouts. Transfer to fundamentally different geometry remains untested. Brief, design and condition seeds determine some common features. Native and shifted groups use distinct instances, so between-view differences are descriptive. Conditional paired comparisons share briefs and proposals.

Each preview estimates visible warm components and minimum width. Predictions include root, margins, exposure, agreement, readback limitations and cost. The evaluator parses the passive file, regenerates expected positions, checks core radii, mark and curve counts and uses a tighter near-palette mask with centre and contour tests. Structural checks do not certify every path coordinate. The same resvg engine underlies both. Known half-resolution views downsample to 128 then expand. Shifted observations use 96 plus a seeded translation on 20 briefs or colour cap on 24. Neither hidden perturbations nor their outcomes enter the selector. The other 84 shifted briefs have resampling alone. The distribution shift indicator does not trigger a special confidence override.

Forecasts and rankings are hashed before evaluation. All 6,144 proposal outcomes are sealed-byte consumer replays. There were 6,010 within-brief distinct encodings summed across briefs, 5,244 passing position, size and structural checks together and 1,087 passing all checks. Correlated proposals do not expand the sample. Physical controls reopened 1,696 files including 160 calibration, 1,152 registered policy outputs and 384 additional margin deliveries. No recorded disagreement. These are real files in an experimental directory, with controlled software views. No physical camera or independent rendering engine.

## I3 | Predicting success

The target is always the first candidate, before choosing. Only 60/384 succeeded. A constant learned from calibration predicts 34/162. The main model starts with .95/.05 simulation confidence and shrinks three nested frequencies with weight five at each level. Context includes small resolution, foreground exposure, slack and analytical eligibility. Nested counts reuse evidence. They are a heuristic estimator, without independent posterior support. All rates freeze before test. The average Brier score fell from 0.13471 to **0.07625**, a **43.4% relative improvement**. Its paired-block 95% interval was 0.05543–0.09721.

| Registered Brier reduction | Point | Simultaneous 98.33% interval | Gate |
|---|---:|---:|---|
| Base minus broad, all 384 | .05847 | .02276 to .09287 | Pass |
| Empty minus broad, 256 known views | .04862 | .02121 to .08066 | Pass |
| Empty minus broad, 192 held-out compositions | .04955 | .02369 to .07649 | Pass |

All clear the preregistered practical point margins and adjusted lower bounds. Bootstrap samples resample 32 whole blocks 5,000 times with seed 31415. Intervals condition on the one fitted history, templates and machine. They do not estimate between-training-run or arbitrary family uncertainty. Other comparisons are exploratory.

| First-proposal predictor | Brier ↓ | Log loss ↓ | AUC ↑ | Five-bin absolute error ↓ |
|---|---:|---:|---:|---:|
| Constant | .1347 | .443 | .500 | .054 |
| Hard simulation | .1328 | 1.835 | .915 | .133 |
| Analytical .9/.1 | .2287 | .706 | .838 | .288 |
| Flag frequency | .0748 | .218 | .915 | .026 |
| Empty history | .1220 | .442 | .915 | .149 |
| Broad | .0762 | .262 | .949 | .063 |
| Native only | .0915 | .301 | .941 | .091 |
| Small only | .0623 | .189 | .951 | .024 |
| Wave only | .0707 | .213 | .926 | .066 |
| Seed parity | .2260 | .630 | .693 | .306 |

Log loss clips probabilities at one part per million. Simple flag frequency edged out the main estimator. The small-only model scored best retrospectively but never accepted a first candidate at .8. History can change willingness to act independently of discrimination.

### Reliability and refusal

| Broad probability band | Count | Mean prediction | Observed success |
|---|---:|---:|---:|
| 0–.2 | 275 | .00008 | .0036 |
| .2–.4 | 10 | .265 | 0 |
| .4–.6 | 4 | .493 | 0 |
| .6–.8 | 46 | .666 | .565 |
| .8–1 | 49 | .958 | .673 |

At .8, hard simulation accepted 109 with 50 errors and missed one success. Broad accepted 49 with 16 errors and missed 27 successes. At matched top-quarter coverage (96, ties by seed), errors fell from 45 to 37. This is ranking evidence, not authorisation. Brier rose from .0361 native to .0404 known small and .1522 shifted, a .1161 absolute deterioration from native. All confident failures came from shift. No specific hidden disturbance can be inferred reliably from an identical preview. The .8 threshold is unsuitable as a delivery guarantee.

## I4 | Which computation paid?

| Policy | Familiar /96 | Held-out /192 | All /384 |
|---|---:|---:|---:|
| First | 25 | 26 | 60 |
| Random | 29 | 27 | 70 |
| Geometry only | 33 | 37 | 83 |
| Frozen analytical | 67 | 58 | 150 |
| Improved analytical | 79 | 126 | 268 |
| Pixel or combined eight | 79 | 114 | 247 |
| First preview pass | 67 | 94 | 205 |
| Calibrated stopping | 75 | 121 | 258 |
| Hindsight eight | 79 | 126 | 268 |

Totals also include 96 wave cases. No retries after selection, so verified first and final outcomes coincide. For the closest original comparison, native plain, frozen achieved 31/32 and combined 32/32. Across views frozen reached 69.8% familiar (95% block interval 62.5–77.1%) and 30.2% held-out (24.5–35.9%). Combined reached 59.4% held-out (52.1–66.1%), a paired gain of 29.2 points (22.9–35.4). **The stronger analytical ranking reached the eight-proposal ceiling.** Moving lines behind cells and preferring radius slack makes this generator unusually amenable to static reasoning. There is no evidence here of extra binary success from pixels beyond that comparator.

Combined prefixes of 1, 2, 4, 8 and 16 yielded 60, 107, 185, 247 and 289 successes. Doubling eight to sixteen gained 42/384 or 10.94 points. Even hindsight had no success in 67 pools of sixteen. Candidate counts stop at sixteen for measured comparisons. No learned value function, 32-way trial or multi-step controller was needed to test the registered stopping rule.

### Transplanting history

In the 192 held-out tasks, replacing empty history with broad changed allocation on 86, increased mean simulations from 3.67 to 5.67 and improved results from 94 to 121. Native-only used 4.16 for 108 successes. Small-only and wave-only exhausted eight for 121 and 126. Irrelevant parity history used 7.92 for 53. This negative control maintains input contexts but replaces outcomes with deterministic pseudo-labels. Frozen replays restore confidence from the original unique roots. This is an in-memory transfer of frequency tables, not a general persistent R-store migration.

### Physical accounting

Windows 11, Intel Core Ultra 9 275HX, release CLI and M4 Python 3.12, OpenCV and resvg-py 0.6.0. The registered runner was called directly through that interpreter. Release CLI review reproduced its aggregate. Randomised operational order within family strata. Gross package counters from the existing E-series meter include background activity. All failed deliveries and decisions are charged. Full coverage for all operational policies.

| Route | Simulations | Success | Wall s | CPU s | Package J | J/success |
|---|---:|---:|---:|---:|---:|---:|
| Frozen | 0 | 150 | 7.874 | 4.922 | 207.26 | 1.382 |
| Combined eight | 3,072 | 247 | 28.706 | 25.484 | 811.06 | 3.284 |
| Adaptive | 2,120 | 258 | 22.109 | 19.484 | 593.02 | 2.299 |
| Margin, separate replay | 0 | 268 | 6.120 | 4.797 | 176.42 | .658 |

The last row measures the prospectively specified rule after examining results. Separate windows preclude a precise speed comparison. On familiar tasks frozen used 38.07 J for 67 successes and combined 128.48 J for 79. No equal-quality energy claim there. Median adaptive count seven, with 187/384 exhausting eight. Controller timing around probabilities, stopping and choice was 10.87 ms total, excluding construction and preview. Fixed combined also computes frequencies for instrumentation. Generation, simulation and final readback are inside the wall totals.

The registered adaptive comparison passed. Wall fell 23.0% and energy 26.9%, with success difference +2.86 points (95% +.78 to +4.95). **Ranking and stopping both changed.** A separate audit applying the calibrated ranking to all eight reached 268/384. Stopping gave up ten successes against that matched ranking. Adaptive also lost eight successes under shift versus standard combined (48 versus 56), and four on familiar tasks. No universal advantage follows.

Calibration acquisition cost 4.052 s elapsed, 2.609 CPU s and 103.18 package J. Fit took .718 ms with unresolved CPU and energy deltas. At the observed aggregate rates versus standard combined, acquisition repays after about 236 tasks by time or 182 by package energy, excluding unresolved fit energy. This assumes stable demand and does not justify calibration against the cheaper margin rule. Process peak 88.10 MB, separate development Python traced peak .945 MB. Shadow evaluation including previews, all counterfactual scoring and decision bookkeeping took 80.19 s and 2,299.12 J outside operational windows. Checkpointing and offline review are separate. No GPU, whole-machine, native allocation or per-candidate energy claims.

## Decision and reproduction

**Defer I5.** First run a fresh I3.1 under hidden viewing changes. Compare margin ranking, simple flag frequencies and calibrated ranking at identical budgets, then vary stopping alone. Give a separate view probe a cost and test when it detects drift. Require recoverable ambiguous compositions and an independent renderer. Preserve multi-step planning, broader I4, learned models and transfer for subsequent research. No defaults changed.

Use [O1 setup](o1-review.md). From the root, the public gallery checker requires no study data. Run 1 resumes keyed checkpoints. The separate margin replay uses run 1. Research commands authorise local trial files, and gallery needs a fresh number.

```powershell
target/m4-env/Scripts/python.exe experiments/check_garden.py
target/release/ami i3 pilot 1
target/release/ami i3 run 1
target/release/ami i3 review 1
target/m4-env/Scripts/python.exe experiments/j_extra.py
target/m4-env/Scripts/python.exe experiments/audit_i34.py 1
target/release/ami imagine "Draw a recursive geometric garden."
target/release/ami imagine calibrate
target/release/ami imagine budget
target/release/ami imagine gallery 2
```

The garden sentence is a bounded ornamental demonstration. Budget and explain inspect the separate calibrated vine task. Calibrate inspects the saved table. The audit key is db301fbea452abe8b7cfe6a8f066a65174dfefd4e34217228dfe7a3a73128669. Keep assertions enabled. Independent accounting recomputes confidence and checks actual files, sharing the contour consumer. This is internal verification, without external peer replication.

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (120 passed), cargo build --release, ami list, plan, converted run, expected frame and time refusals and bench --iterations 100000. Median ns per pair 230.26 inline, 247.28 reused, 272.72 planned and 6.755/78.048/82.402 preconstructed. Perception passed 10. Isolated experiments discovered 108 with eight optional vision skips. M4 reran all 11 calibration, imagination and O1 tests. Ran O1 and I1 reviews, audit_o1, audit_i12, check_studio, a2_audit, r1_audit, audit_e41, a3_audit, m5_audit, a4_audit, a41_audit, e42_audit, l_audit, l_verify, l21_audit and l23_audit on historical runs. All passed. Public gallery replay reproduced eleven SVGs, six forecasts and the layer correction.
