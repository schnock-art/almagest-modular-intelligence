# Round 033 | Grammar, delegation and consequences

[Registration](rose-protocol.md) · [Engineering and retrospective review](rose.md)
· [Independent reduction](../experiments/audit_round033.py)

Study run by the operator on the registered implementation at 8b170ef.
Replay passed. Codex rechecked the opening, audit digest, prediction seals
and model byte counts, then independently reduced all twelve point estimates
from stored outputs. Garden labels come from the registered oracle.
Intervals are the original 2,000-draw paired descriptive 95% intervals
over construction, scene block and seed. One author, sixteen triplets,
four blocks and three fits. Seeds share requests. These are descriptive
threshold decisions without significance tests.

|Forecast|Observed|Denominator or comparison|Interval|
|---|---:|---|---|
|F01 retrospective exact|62.3264%|359/576|—|
|F02 fresh Comprehensive|60.4601%|2786/4608|47.81 to 72.09|
|F03 vs Standard|+0.2821 pp|2786 vs 2773|−6.40 to 6.97|
|F04 corruption training|−0.8898 pp|2718 vs 2759 / 4608|−2.50 to 0.52|
|F05 clean loss|−0.5425 pp|2707 vs 2732 / 4608|−1.84 to 0.46|
|F06 material discrimination|100%|442/442|census|
|F07 prevented commitments|100 pp|442 vs 0 / 442|census|
|F08 avoided clarification|100%|134/134|census|
|F09 count delegation|+63.0859 pp|1078 vs 109 / 1536|42.97 to 80.73|
|F10 factorised exact|+56.3368 pp|649 vs 0 / 1152|39.58 to 72.92|
|F11 lossless reduction|96.3612%|42,939 vs 1,180,032 bytes|—|
|F12 wide / small|1.0294×|45.5 / 44.2 µs|—|

## Decisions

- **H1 missed.** Increasing volume from 576 to 2,304 training requests
  gave +2.86 points (−1.76 to 8.23), below five. At fixed volume four
  triplets beat one by 13.09 points (1.78 to 24.68). Historical F03
  confounds capacity and epoch. No equivalence conclusion.
- **H2 missed.** The corruption-trained arm improved clean accuracy by
  25 cases but lost 41 on the registered perturbations. The unchanged
  arm itself scored higher on perturbed than clean text. No general
  robustness benefit established.
- **H3 passed with supplied alternatives.** All 64 incomplete cases
  abstained. Immediate output alone missed 184 material conflicts.
  Structural comparison alone over-clarified 38 equivalent pairs.
  Nearest choice commits by design. Generated candidates recovered
  480/576 complete pairs and abstained on 96 material cases. No human
  intent recovery or authority follows.
- **H4 passed.** Development paired answer accuracy selected cross
  (34.03% vs bins 31.25%). On new in-range counts the combined typed
  and solver route achieved 70.18% vs 7.10%. The answer model saw
  engineered relational counts but no typed supervision. F09 ranged
  from −11.46 to +97.92 points by family. Extrapolation was separate,
  333/453 vs 0/453. No evidence of superiority over all direct models.
- **H5 passed.** The flat head never predicted an omitted class correctly.
  Slots allow combinations by construction. The residual 503 errors and
  the flat arm's missing positive labels limit any broader inference.

## What changed with wording?

The new full model was exact on all familiar requests at both sizes.
Unfamiliar accuracy was 58.75% with eight objects and 58.98% with sixteen.
Grammar effect −41.13 points (−57.58 to −25.92), size +0.12 (−0.48 to
0.65), interaction +0.24 (−0.95 to 1.30). Larger scenes also change layout.

**Post-hoc diagnosis.** Comprehensive scored 100% on family 8 but
0% on family 10. Every one of the 288 family 10 seed-requests predicted
the wrong direction. This construction states the anchor's position
relative to the target, reversing the relation needed by the executor.
The error pattern is consistent with copying the surface direction.
Test that explanation with fresh role reversals and counterbalanced
word order. Do not reuse these cases to establish generalisation.

## Resources and disposition

Full training used 434 of 4,096 buckets for 454 distinct features, about
144 active per request. Compression removes unused rows and compresses
the remaining array. Inference used dense weights. The timing comparison
uses different historical models, includes feature extraction and decoding,
and excludes execution. No scaling law, energy or peak RSS claim.
Recorded fit time across new arms was 9.13 s.

Original synthetic inputs, historical models and permitted outputs as
registered. No new external inputs, teaching or weight release. Release
only inspected original aggregate results under project terms. Retire
all opened constructions, layouts, contrasts and garden cases. Keep raw
evidence private. Reproduce locally with M4 Python on
`experiments/audit_round033.py` and `.\scripts\rose.ps1 Analyze -Profile Study`.
