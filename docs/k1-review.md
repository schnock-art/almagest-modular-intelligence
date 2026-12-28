# K1 | How much must two Nodians share?

**Eight shared examples gave 89.81% accuracy. At 64, a simple affine adapter beat the anchor map by 5.15 percentage points.** Keep the adapter as a baseline for future experiments. Leave execution defaults alone and proceed to F1 + F2.

[Reproduction and contracts](k1.md) · [gap analysis](k1-gaps.md) · [registration](k1-protocol.md) · [aggregate run 1](k1-review.json) · [independent calculations](k1-audit.json)

## What transferred

Both sides learned their own centred radial basis codes on separate observations. Both received the same feature definitions, preprocessing, reference identities, task direction and answer convention. All 128 pairs passed the native screen. Each pair contributed 256 unseen decisions on each task. Layout compares coordinates of points and meter compares channels. The results support functional cooperation in two supplied worlds. Neither geometric alignment nor accurate execution establishes common meanings independently or general understanding.

The raw donor head averaged 50.60%, random control 49.28%, donor 96.38%, recipient 96.31% and local training on 64 labels 92.83%. A donor head refitted to 64 cosine coordinates achieved 96.56% on its own side and 91.12% on the recipient (layout 93.71%, meter 88.54%). The relative codes had mean similarity .973 despite that loss. Centring scored 91.49%, distance 90.12%, unit distance 89.66% and ordinal 89.30%. Orthogonal fitting reached 94.43%, affine 96.27% and ridge 96.52%. The latter two reuse the existing donor head. Mean effective rank 6.93 and median condition number 177 suggest checking stability before extrapolating.

### Registered decisions

Percentage points with 98.75% percentile intervals from 10,000 paired resamples of whole encoder pairs stratified by domain. Four directional lower bounds control multiplicity. These intervals describe repeated schooling within the chosen worlds.

| Contrast | Change | Interval | Required lower bound | Verdict |
|---|---:|---:|---:|---|
| F02 cosine 64 vs raw | +40.52 | 36.94 to 44.22 | +10 | pass |
| F03 vs full native | −5.19 | −5.96 to −4.41 | −5 | inconclusive for noninferiority |
| F07 coverage vs random at eight | −1.33 | −2.96 to +0.15 | +2 | fail |
| F09 affine vs cosine 64 | +5.15 | 4.38 to 5.93 | +2 | pass |

F01 held for all 32,768 decisions under shared orthogonal change and positive uniform scaling. Both operations cancel in the normalized dot product. Mean block maximum errors were 6.25e−16 and 5.18e−16. Translation by two left 50.19% agreement, subtracting the offset restored geometry within 3.29e−15 on average by that metric. Anisotropic scaling and cubing retained 74.35% and 88.53% agreement. These are invariance checks on the same code. Independent education need not preserve angles.

F04 recipient widths 8, 32 and 64 gave 88.74%, 91.43% and 92.28% transfer, changes of −2.38, +0.31 and +1.16 points from width 16. All three native means exceeded 95%. Biased schooling retained 95.57% locally yet transferred at 71.88% with only three acceptances. Removing information for the second task reduced both routes to about chance there while primary native/transfer remained 97.25/88.27%. Erasing primary information gave 49.87/50.28%. More shared references cannot reconstruct a distinction absent from every input code.

| Shared pairs | 1 | 2 | 4 | 8 | 16 | 32 | 64 | 128 | 256 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Cosine % |60.45|68.00|79.72|89.81|91.01|91.27|91.12|90.56|89.73|

F05 gained 1.32 points from eight to 64, F06 lost 0.56 from 64 to 128. F08 shuffling correspondences cost 40.40 points. Order is essential. In [post-hoc sensitivity](k1-sensitivity.json), scaling the .1 penalty by k/64 gave 89.05%, 91.12% and 91.50% at 8, 64 and 256. The apparent downturn depends on regularization. Ridge averaged 83.87% at eight, 94.20% at 16 and 96.14% at 32. A small-budget cosine advantage warrants a fresh comparison before selecting a crossover.

## Investigation and adoption

Fixed, coverage, disagreement and boundary strategies ended at 91.01/91.53/91.33/90.88% at 16. With independent 32-label checks at 8, 12 and 16, 96 pairs already stopped at eight. In the same order, mean references were 9.41/9.41/9.31/9.47 and accuracy 90.38/90.63/90.62/90.52%. Selection requires scoring the local pool and refitting. Direct training on as many labels as those checks used scored about 90.8%. No compelling return for active requests. Full curves use shadow executions beyond stopping.

F10 rejected all 256 erased or silently inverted attempts. The 85% gate accepted 117/128 clean attempts, five below threshold on final evaluation, and rejected three that would have passed. Installed accuracy including native fallback was 92.23%. Retaining the private second head preserved its 96.30% accuracy. Rollbacks restored baseline across all pairs. This protects specialization through separation. There is no evidence here about destructive weight updates.

A score alone allowed 39 partially reversed sets (ten weak), one shuffle and two each of duplicate and near-duplicate controls. Stale codes passed zero times and refreshed ones 116 times. Declared identity and revision failures are separately guarded. On doubling inputs with unchanged answers, 67 of 117 previously accepted cases fell below threshold. Mean shifted transfer was 79.15% vs native 91.53%.

Post hoc, 128 fresh shifted labels admitted 52/128 including four weak cases. Training locally on those labels averaged 92.10%, ridge 90.44%. On ordinary data the original 128 validation labels used as training gave 94.61%. Choosing among cosine, affine and ridge by validation alone averaged 96.40% and selected cosine six times. Training consumes the independent check, so a deployed local route still needs its own validation. Neither this selection rule nor the shift experiment was a primary test.

## Cost and independent checks

F11 layout median paired batch ratio 1.925. Wall times for 256 queries were 61.44 µs anchored and 31.96 µs native. F12 incremental setup medians were 206.32 and 97.56 µs. Among 50/64 accepted pairs within quality limits, none broke even with refitting. With an already fitted head (57.32 µs setup), all 50 won at one batch and none at two, four or sixteen. The pooled accuracy gate also failed. These figures include local copying, encoding, fitting as applicable and validation scoring. They assume owned encoders and cached donor codes and exclude installation safeguards, transport and acquiring labels.

[Supplementary windows](k1-cost.json) on 16 further layout pairs, 4,096 warmed repetitions per 256-query two-output batch. Medians below use process CPU time and gross Windows PDH package 0 energy per correct primary answer. Each window stores wall ns, CPU ns, joules and correct count per batch. Repetition improves timing resolution, leaving only 4,096 distinct queries across pairs. Package readings include background load and omit other system power. Differences are descriptive.

| Route | Wall µs/batch | CPU µs/batch | µJ/correct |
|---|---:|---:|---:|
| Native |33.85|33.57|5.21|
| Ridge |40.27|41.96|6.30|
| Cosine |65.84|64.85|10.87|
| Pre-normalized |59.21|61.04|9.51|
| Compact |45.31|45.78|6.86|

The [follow-up](k1-followup.md) folds normalized references into the linear head. Storage drops from 9,232 to 272 bytes, matching native parameters. The affine map alone costs 2,176 bytes. Audit replay repeated 128 blocks excluding timings, checked expanded distances and augmented least squares plus Rust cosine, and found zero changed compact decisions in 65,536 (maximum error 2.22e−15). Compact deployment still needs provenance for validation and revision. A separate full cycle including schooling, installation, prediction and rollback took 4.108 ms, guarded installation .919 ms. Phase records include traced allocation peaks, which omit untracked native memory.

## External challenge

[Results](k1-external.json) use 256 newly retired CLEVR validation scenes and supplied counts, 95 with more cubes than spheres. Eight synthetic fits reuse this single panel. At widths 16/32, cosine averaged 85.06/84.38%, ridge 94.24/93.85% and native 93.26/96.24%. Direct comparison is exact. This tests count inputs only.

Across 16 graph fits, mixed queries were 93.53% positive. Even ridge at 89.16% and cosine at 59.03% lost to always positive. Transit was 25.56% positive. Cosine 68.53% and ridge 62.92% lost to always negative. Reading root degree solved the stated task exactly. Identical summaries with capacity answers zero and two expose a harder representational failure. A capable direct rule must remain available.

## Ninth exhibition

![Donor](k1-gallery/donor.svg) ![Recipient](k1-gallery/recipient.svg)

![Eight](k1-gallery/initial.svg) ![Twelve](k1-gallery/aligned.svg) ![Reversed](k1-gallery/reversed.svg)

Separate scales show the first two of sixteen coordinates. The diamond marks a query, gold the initial observations and red the additions. Each spoke uses radius 62 + 45 times cosine from noon in reference order, white for donor and gold for recipient. In this selected meter demonstration, adding 202, 253, 84 and 81 moved diagnostic accuracy from 81.25% to 93.75% on different samples. Validation reached 92.19%. Final accuracy moved from 78.91% to 90.23%, reversed order gave 60.94%, affine 94.92% and native 96.09%. Query six was chosen afterwards to illustrate correction and reversal. The illustration supplies no independent evidence.

## Recommendation

Proceed to F1 with explicit hard validity checks alongside graded similarity and uncertainty. In F2 compare seeded variation with fixed exploration at equal scoring, diagnostic and refitting budgets. Later K2 can test local reversible imports with stale-state detection, disjoint revalidation and ridge controls. K3 merits a bounded donor-selection test only with independent histories, mismatched high-performing donors and local acquisition at equal total cost. Evidence here covers a shared schema and a single pair at a time. It gives no economic warrant for automatic exchange or population deployment.
