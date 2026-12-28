# Between Order and Wildness

**Context and controlled variation helped. Fuzzy logic had no general advantage over simple continuous scores.** The most reliable way to vary a drawing was to identify which parameters its intended use could tolerate changing. That makes A4.3 and A4.4 the next experiments.

[Protocol](f12-protocol.md) · [Commands and measurement definitions](f12.md) · [Registered results](f12.json) · [Post-hoc results](f12-extra.json) · [Cost windows](f12-cost.json)

## The tenth Nodian exhibition

### The forest · Three tides

![Ochre sunrise](f12-gallery/forest0.svg) ![Winter moon](f12-gallery/forest1.svg) ![Blue hour](f12-gallery/forest2.svg)

Each tree follows the same four levels of branching. Shorter limbs inherit an angle and draw their own curvature. The fork on one side can change while the other side keeps its history.

### The same intention · Three individuals

![Night](f12-gallery/sibling0.svg) ![Paper](f12-gallery/sibling1.svg) ![Ember](f12-gallery/sibling2.svg)

Twelve tapered leaves, twelve points of light and a fixed heart. Seed and palette change together here. This is a curated illustration. The controlled comparison below separates parameter changes from hue.

### The continuum · Wind arriving

![Still](f12-gallery/wind0.svg) ![Stirring](f12-gallery/wind2.svg) ![Bending](f12-gallery/wind4.svg)

![Gust](f12-gallery/wind6.svg) ![At the edge](f12-gallery/wind9.svg) ![Beyond](f12-gallery/wind12.svg)

### The limits of variation

The last image deliberately loses part of the flower. In this sequence the first tip exits at step 10 of 12. At step nine every tip remains within the frame even though measured half-turn regularity has fallen from 1 to about .11. Containment of tips is weaker than full contour containment.

### One seed · Three intentions

![Gather](f12-gallery/intent0.svg) ![Balance](f12-gallery/intent1.svg) ![Scatter](f12-gallery/intent2.svg)

The same 64 candidates face three different centres, radii and petal preferences. Only the middle selection passes the separate standard centre and radius test. Changing the brief changes which test is appropriate.

### Operator gallery · One intention

![Minimum](f12-gallery/min.svg) ![Product](f12-gallery/product.svg) ![Weighted arithmetic](f12-gallery/weighted.svg)

Minimum chose index 47, product 7 and weighted arithmetic 43. All three passed independent red-core observation. I chose seed 2400503 after searching for three different winners and designed the palette, layout and displayed steps. The small ornaments have extra decoration for exhibition. The registered experiment uses simpler flowers. [Catalogue](f12-gallery/catalogue.json) records construction seeds, scores where selection applies, visible measurements and byte digests. The gallery uses AMI's O1 marks and its local renderer. No human ratings were collected.

## Registered findings

The protocol was committed at 8b0bcb2 after four development blocks. Run 1 contains 48 independent seeds in three strata of 16 with five, six or seven flowers. These sizes share a ring construction. They are not three independent artistic traditions. Candidates, pixels and edits within a block belong together. Intervals below use 10,000 paired stratified whole-block resamples. Central 99% bounds cover the five primary contrasts with Bonferroni adjustment. Each cleared its practical lower bound. Other comparisons are descriptive.

| Forecast | Observation | 99% interval or denominator | Required gain |
|---|---:|---:|---:|
| F01 contextual vs fixed hit accuracy | +31.58 pp | +28.39 to +34.90 | 5 pp |
| F02 preserved interpretation | 1,536 | 1,536 | exact |
| F03 minimum/product disagreement | 13 | 48 | descriptive |
| F04 product/weighted disagreement | 13 | 48 | descriptive |
| F05 invalid high-score passes | 0 | 48 | zero |
| F06 product vs crisp service | +13.14 pp | +8.12 to +18.97 | 2 pp |
| F07 identical replay | 48 | 48 | exact |
| F08 addressed retention gain | +100 pp | +100 to +100 | 50 pp |
| F09 walk minus independent forms | −2.44 | −4.21 to −0.67 | descriptive |
| F10 aware vs random validity | +27.05 pp | +25.03 to +29.17 | 10 pp |
| F11 product delivery, 64 vs 16 | +39.58 pp | +20.83 to +58.33 | 5 pp |
| F12 mathematical / raster median time | .00720 | 2,241 valid candidates | descriptive |

### F1 · What context bought

An independent squared-distance disk test gave 1,536 correct linear contextual decisions vs 1,051 fixed and 1,414 Gaussian. Rotation, translation and joint unit scaling preserved all contextual answers. **Direct relative comparison also got 1,536.** Radius was supplied, and the linear half-height threshold exactly encodes that boundary. The result demonstrates the value of the correct scale. It cannot establish that fuzziness discovered the intended meaning. A fixed physical clearance should stay fixed when only the surroundings grow.

In the exploratory size control a reading of 12 had smallness .40 among neighbours 8, 10, 12 and .88 against 40, 50, 60. Replacing the first population's 12 with 1,000 pushed mean-based membership to .982 while median-based stayed .40. An unobserved reference remains unknown. A ten-pixel reading with one pixel error spans .45–.55 at scale 20. Choosing the midpoint would conceal a possible reversal at .5.

On allocation, observed demand was independently perturbed after selection. Throughput means were 68.16% crisp, 80.89% minimum, 81.30% product, 80.39% weighted, 81.51% mean and Łukasiewicz, and 83.63% direct expected service. Boolean ties favour early candidates. Keeping magnitude helps. No advantage over direct service was established. In 48 exploratory graph pools, density ranking served 54.30% of node pairs within two hops vs 23.82% for the first graph and 58.26% for the best available. Density misses topology.

Duplicating a grade of .8 sixteen times leaves minimum and mean at .8, drops product to .028, drives Łukasiewicz to zero and raises probabilistic sum almost to one. The sum has no event interpretation here. A contradictory pair .9 and .1 averages to .5. Minimum gives .1. Product favours (.4,1) over (.6,.6) while minimum reverses them. A one-point shift of the horizontal target on the unit scale (.01) changed one of 48 product winners. Pareto filtering left 17.69 choices on average. Missing membership propagates. Hard validity is checked separately. The 48 veto controls repeat the same logical case and provide no statistical assurance against other implementation bugs.

### F2 · What randomness bought

Addressing each child by path retained 672/672 unrelated draw records after insertion. A single sequential stream retained 0/672. This follows from the edit location and stable role identity. Renaming an ancestor or changing an inherited transform can still move every descendant. Seeded replay covered all random pool parameters and first SVGs. The independent audit replayed all blocks, checked 192 Rust calculations and found zero delivery differences under a second mask. The first audit tried requiring 26-pixel separation. That would impose an extra outer-petal clearance. There were 29 close envelopes among 3,072 proposals. Every red centre pair cleared the required core diameters.

| Generator | Valid / 3,072 | Distinct forms per block | Geometric bins per block | Verified first analytical hit / 48 |
|---|---:|---:|---:|---:|
| Sweep | 2,448 | 21.67 | 4.00 | 48 |
| Grid | 2,384 | 15.00 | 49.67 | 48 |
| Halton | 2,224 | 26.33 | 33.33 | 48 |
| Uniform | 2,241 | 28.96 | 30.79 | 44 |
| Reflected walk | 2,378 | 26.52 | 24.29 | 42 |
| Local Gaussian | 3,065 | 21.67 | 16.13 | 48 |
| Constraint-aware | 3,072 | 34.33 | 11.23 | 48 |

The last column is a post-hoc geometry selector with a rendered final check. Deterministic pools repeat, so 48 deliveries give little evidence about novel goals. Constraint-aware sampling trades spatial coverage for validity. At a separate measured 300 µs cap including structure checks, mean distinct forms were 34.33 aware, 28.96 uniform and 26.48 walk. Most routes reached 64 early. Petal-count tuples preserve order and ignore palette and jitter, but a rotation can still change tuple identity. Uniform thumbnail RMS was 13.84 on the 0–255 red channel. This is an appearance proxy, without a human novelty threshold.

### Combined selection and delivery

| Nested proposals | 1 | 2 | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Crisp successes / 48 | 2 | 2 | 2 | 6 | 10 | 13 | 14 |
| Product | 2 | 2 | 3 | 6 | 15 | 25 | 34 |
| Minimum | 2 | 1 | 2 | 7 | 15 | 25 | 38 |
| Mean | 2 | 2 | 3 | 6 | 13 | 23 | 32 |
| Weighted | 2 | 2 | 3 | 6 | 13 | 22 | 31 |

One product retry raised 34 to 40. Full pixel knowledge found 44 attainable. More choices sometimes hurt individual selectors. The last 32 proposals bought nine more product deliveries, versus ten for the preceding 16. Doubling the search budget has no universal value.

In 48 fresh perturbation seeds at strength .5, moving only the phase/petal parameter yielded 10 distinct valid structures and 48 successful deliveries. Changing all four parameters yielded 18 and 22 respectively. Both preserved hard validity in all 48. At strength one, unrestricted changes left 33 valid and five delivered. The restricted route still delivered all 48 despite its mean product falling to .664. A graded goal penalised changes the consumer ignored.

For eight further seeds under independent and spatially coherent leaf variation, a 13-step search for regularities .8, .5 and .2 achieved mean absolute error .0285 on the same measured proxy. One of 16 paths contained an increase. Foreground centroids drifted by up to 28.79 pixels. Reverse traversal regenerated each byte digest. This demonstrates reversible parameter control and lookup on observed levels. It provides no evidence of autonomous concept discovery.

### K1 connection

In 32 new meter pairs, rank cosine, affine and ridge by overall validation or product of accuracy in two input regions, retaining an independent-of-training .85 validation gate and native fallback. The same validation data ranks and screens, so held-out labels alone evaluate outcomes. No installation was attempted. Choices differed once. Accuracy was 95.53% scalar, 95.57% regional, 95.68% ridge and 95.91% native. After doubling inputs those means were 88.07%, 88.10%, 87.88% and 87.87%. Eight scalar selections with at least 90% validation fell below 85% under shift. K2 still needs new validation evidence.

## Economics

The registered four-grade product took a median 23.9 µs versus 3,317.5 µs to construct, rasterise and inspect a candidate. These span different operations. The arithmetic shortcut does not independently verify delivery. Separate warmed phases measured 7.71 µs for four grades and .669 µs for typed product vs .188 µs plain. A cached definition lookup cost .056 µs vs .510 µs construction. Reuse after one construction can pay if scope and scale are unchanged. Never cache a membership across changed observations or populations.

| Fresh supplement | Verified / 16 | Wall ms/attempt | CPU ms/attempt | Gross J/success |
|---|---:|---:|---:|---:|
| Product 16 | 10 | 3.50 | 3.50 | .223 |
| Product 64 | 11 | 3.89 | 3.91 | .203 |
| Retry 64 | 13 | 4.90 | 4.88 | .204 |
| Analytical 64 | 16 | 3.42 | 3.42 | .126 |
| Full preview 64 | 16 | 150.47 | 148.44 | 4.967 |

The extra 48 proposals bought just one additional product delivery here. Full preview never recovered its cost against known ring geometry. The analytical rule was designed with the consumer specification and merits fresh testing with occlusion or renderer shift. Four interleaved Windows PDH package 0 windows per route included failures. Cheap routes repeat each brief 24 times and preview once. These are gross counter readings subject to background activity and counter resolution. Repeats are timing samples only. Traced peak memory reached 920,691 bytes for a fresh output check vs 1,248 for four grades, excluding untracked native allocations.

## Decision

Proceed to **A4.3 and A4.4**. Infer which changes preserve an independently tested goal, then try to break those proposed invariants. Keep analytical and deterministic controls. F3 should compare construction and correction under actual rendering changes. F4 needs independently elicited interpretations of modifiers and missing context. F5 should count structural novelty after removing irrelevant symmetries. Keep K2 gated. No deployment change follows from these bounded synthetic experiments.
