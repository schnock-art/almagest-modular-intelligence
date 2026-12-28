# L2.2 | More expressiveness without more weights

[Registration](l23-protocol.md) · [Aggregate ledger](l23-results.json) · [Grounding](l3-review.md)

**Both language gates passed.** On 768 fresh CLEVR validation questions, expanded deterministic interpretation recovered 393 faithful goals (51.17%), up from 125 (16.28%). That leaves 375 failures. Keep experimental graphs separate from the public grammar. Adding a learned fallback recovered three more faithful goals and issued 33 additional wrong answers.

## What the original representation missed

The read-only L2.1 audit re-executed all 1,508 outside-chain references. First distinguishing operation counts were 634 same-attribute relations (170 material, 166 size, 154 shape, 144 color), 373 attribute comparisons (114 size, 94 material, 83 shape, 82 color), 199 count comparisons (72 greater, 72 less, 55 equal), 183 unions and 119 intersections. Independent branches and references recur across these categories. B1 could execute them already. This diagnosis does not assign independent counts to overlapping nesting, binding and scope errors. The historical panel supplies no distinct count of failures requiring difference, implication or general quantification.

The new ami.semantic.v2 contract compiles up to 48 typed nodes with backward-only references. It shares identical subexpressions and validates sort, edge, operation, evidence fields and final goal. B1 handles its original operators. Scope tests exercise the additional set difference, negation, universal subset, existential intersection and Boolean operators. The operator repertoire exceeds the exposed natural-language grammar. On a complete empty set, existence is false, count zero and universal membership true. Unknown collection, absent attribute, invalid frame, duplicate supplied IDs or nonunique definite reference block a definite answer. Explicit completeness and observation-relative axes are assumptions of this supplied-world experiment.

Serialized reference plans averaged 11.40 nodes and 290 bytes versus 10.88 nodes and 376 bytes for the shared graph with metadata. Sharing reduced repetition but increased wire size. Strict term equality and commuting-filter equivalence remain distinct. Size and validation overhead need separate evaluation before deployment.

## Fresh evidence and forecast measurements

The sample used one question per image, 90 external question families, no images or labels in translation. CLEVR is externally generated and can reuse familiar templates. No new human-authored submissions were available. The only local contribution was the earlier development fixture. Fresh images are disjoint from all 3,887 retired through L2.1. Controlled examples are development or regression tests. Preparation followed PR #21 from 4a70610. The family bootstrap used 20,000 paired draws and central 98.75% intervals across the four gates.

* H1 represented 768/768 versus 205/768 under the frozen chain ceiling. The gain was 73.31 percentage points [60.68, 84.68]. Supplied execution matched all 768 gold answers. No claim beyond the CLEVR algebra follows.
* H2 faithful gain was 268/768 or 34.90 points [26.69, 43.55]. Wrong issued difference was 0/768 [0, 0]. Zero discordances give a degenerate interval. This cannot establish safety on other constructions. Exact wire matches rose from 39 to 95. The larger fidelity counts allow commutation and shared dependencies.
* Changing the admissible graph alone leaves a deterministic chain's interpretation unchanged. Of 393 faithful expanded requests, 133 were inside the 205-question linear subset, 260 outside. The remaining eight net gains within the subset reflect parser changes. More expressive admission and actual language recovery must be separated.

| Translator | Faithful | Correct answers | Wrong issued | Abstentions |
| --- | ---: | ---: | ---: | ---: |
| Frozen deterministic chain | 125 | 125 | 0 | 643 |
| Original optional 8K | 13 | 63 | 84 | 621 |
| Expanded rules | 393 | 397 | 0 | 371 |
| Expanded learned fields, 51K seed 17 | 178 | 278 | 73 | 417 |
| Rules then fallback | 396 | 407 | 33 | 328 |
| Confidence gate | 391 | 395 | 16 | 357 |
| Independent agreement | 175 | 177 | 0 | 591 |

All columns use the entire compatible expanded population of 768. For comparison the frozen rules recovered 125/205 of the chain-compatible subset. The expanded learned arm recovered 80/205 on that subset. Its fields come from the frozen diverse 2,048-bin model. Deterministic branch splitting and operator selection remain substantial assistance. This is the sole translator on that arm, not autonomous learned graph generation. Unresolved references caused 37 of the expanded rule failures, with 334 translation refusals. Agreement is conservative but shares grammar errors.

Hit rates for seeds 17, 43 and 79, shown as counts out of 768:

| Held training recipe | Linear | Expanded |
| --- | --- | --- |
| 12,825 coefficients | 78, 79, 79 | 192, 192, 191 |
| 51,225 coefficients | 75, 75, 75 | 178, 178, 178 |

The expansion at fixed larger capacity gained 103/768 (13.41 points). Increasing capacity at fixed linear interface lost 3.67/768 on average. The intervention changes operator parsing and use of the learned goal head along with graph expressiveness. No new training, new vocabulary from held questions or parameter sweep. Results support investing in binding and composition first. They do not identify an isolated causal effect of graph syntax.

## Why execution success can mislead

The selected learned route had 100 answer matches without structural fidelity. Of these, 99 had a defined probe. Changed scenes falsified 24, or 24/278 of all apparent successes. The expanded deterministic parser also had four such matches, of which three were falsified. Reversing axes, recoloring, removing the last object and inserting a duplicate with corresponding adjacency were finite checks. Remaining matches are unresolved. The probes stop at the first counterexample. They took 53.7 ms for the learned cases and 2.2 ms for the deterministic cases, including scene copying. The separate list interpreter replayed every reference and 6,209 proposed programs across arms. It shares the frozen question sample and transformations. There was no independent human review.

## Costs and reproduction

CPU-only on the [E4.2 workstation](e42-hardware.md), local M4 and L2 interpreters. Deterministic median/p95 translation was 13/33 microseconds versus 265/701 for learned fields. Median validation plus execution including refusals was 33 versus 44 microseconds. Counterfactual work is excluded. The supplemental process replay over all 768 inputs took 2.029 s for 54 rule passes and 2.159 s for eight learned passes. Worker CPU time was 2.016 and 2.156 s. Peak worker memory about 131 MB. Gross package energy was 72.97 and 64.82 J respectively, about 3.44 versus 45.52 mJ per faithful result and 3.40 versus 29.15 mJ per answer hit. Charging the full bank of alternatives to a single route would distort this comparison. Router timing uses constituent times and selection work. No new model training or GPU inference. See L3 for counter limits.

Use the release build, pinned local [L2.1 environment and run 2](l21.md) with its private weights, M4 interpreter and B1 cache. Raw cases and proposals stay under target/experiments/l22/1. The last two audit commands require L3 run 1 too.

```powershell
target/release/ami l22 pilot
target/release/ami l22 graph --question "Are there more cubes than spheres?"
target/release/ami l22 run 1
target/release/ami l22 review 1
target/release/ami l22 trace 1 --case 136
target/m4-env/Scripts/python.exe experiments/l23_audit.py 1
target/m4-env/Scripts/python.exe experiments/l23_cost.py
```

The last diagnostic preserves its first completed cost2 file. Use a fresh workspace for new measurements. Resume only matching inputs. New run numbers alone do not create fresh samples.
