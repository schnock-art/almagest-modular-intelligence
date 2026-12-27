# A4.1 + R4.1 | When does the evidence run out?

**Use disagreement to save observations when measurement is expensive. Keep direct evaluation and caching for repeated goals.** AMI can detect incompatibility with all 116 supplied explanations. Even perfect agreement across all 13 weak orders can hide an unobserved exception. A unique fit is conditional on the vocabulary and observation contract.

## Reproduce and inspect

Base aa560a0 on origin/main. [Registration](a41-protocol.md) frozen at 8099b44 after development seed 107000. [Aggregates](a41-measurements.json), [independent checks](../experiments/a41_audit.py), [revision](a41-revision.json) and [sensitivity](a41-sensitivity.json). Windows 11 build 26300, balanced power, Intel Core Ultra 9 275HX, 31.4 GiB, Rust 1.100.1 release, M4 Python 3.12. Run 1 completed in 8.91 s, 530314 checkpoint bytes, manifest SHA256 b61d12d31f2e52d12fdc73017e5a3fea25c3188f56a6cc1bce2c63050b7dc2d1. Main blocks totalled 636 ms wall and 516 ms driver CPU excluding setup, external panel and energy trials.

Use the M4 environment and pinned B1 CLEVR cache. Resume only identical builds. Use an unused number throughout for replication. No new confirmation claim for these groups.

```powershell
cargo build --release
target/release/ami a41 pilot
target/release/ami a41 run 2
target/m4-env/Scripts/python.exe experiments/a41_audit.py 2
target/release/ami a41 review 2
target/m4-env/Scripts/python.exe experiments/a41_memory.py 2
target/m4-env/Scripts/python.exe experiments/a41_sensitivity.py 2
```

Inspect local run 1 with these historical views. Use --block 0 through 31 and --index 0 through 7 for trace targets.

```powershell
target/release/ami a41 inspect 1 restricted
target/release/ami a41 inspect 1 depth
target/release/ami a41 trace 1 counter
target/release/ami a41 boundary 1 sparse
target/release/ami a41 evidence 1 sensor
target/release/ami a41 retain 1 noisy
target/release/ami a41 history 1 restricted
target/release/ami a41 cost 1 low
target/release/ami a41 hierarchy 1
target/m4-env/Scripts/python.exe experiments/a41_memory.py 1 0
```

## Primary results

32 paired generator blocks, 109000-109031. Ten thousand joint block bootstrap draws, seed 109999, two-sided Bonferroni 98.75% percentile intervals. The unit is the complete block. Fixed grammar, regimes and repeated cases limit inference to these generators. The second scorer shares records and investigator but independently interprets primitive rules, rebuilds candidate sets, checks acquisition and recomputes effects. It verified 2304 paths, 4128 monotone contexts, 1664 evidence panels, 448 retained sets, 288 clone or live comparisons, 1728 hierarchical answers and 640 service trials.

|Hypothesis and effect|Mean|Interval|Gate|Decision|
|---|---:|---:|---:|---|
|H1 saving in capped acquisition loss|28.40%|24.83 to 31.78%|>20%|Supported|
|H2 smaller of error prevention and valid coverage|91.57%|90.96 to 92.09%|>75%|Supported|
|H3 reduction in false support|96.88 pp|96.88 to 96.88 pp|>30 pp|Supported|
|H4 additional correct recovery|50 pp|25 to 75 pp|>15 pp|Supported|

None of the four primary tests was rejected. The gates do not test general economic superiority. H3 has no variation under the scripted attack mix. The bootstrap cannot estimate uncertainty about new attack types. H5-H7 and follow-ups are descriptive.

## What a contradiction establishes

The worker compiles the A4 grammar through A1 on every weak order of three channels. A consistent subset is a version space. No survivors with opposite labels on one rank signals inconsistency in the projection. Without such a clash, no survivors demonstrates that this finite grammar cannot fit the observations. Neither result diagnoses the cause.

The representable control was supported in all 32 blocks. The deeper between-in-either-direction predicate was incompatible in all 32. Sum, piecewise, local exception, hidden input and noisy controls all collapsed to conflicting labels at identical ranks. With equality unavailable, competing explanations remained. The shifted magnitude rule agreed with strict order on every accessible input yet reversed above ten. Both received the same support in all 32 pairs. There is no basis for a reliable unseen-domain decision from these data alone. The controls share templates across blocks. They are logical demonstrations, not 32 independent discoveries of missing operators.

Under uniform target sampling the first surviving rule after two observations was correct 3.13% of the time against mean uniform posterior 3.37%, Brier 0.0305. This exploratory check cannot validate confidence under noise, biased sampling or missing operators. The initial candidate agreeing with observations, being uniquely identifiable, passing separate validation and being valid for new meanings are distinct properties.

## Query choice and cost

Every arm gets two shared observations and up to ten distinct additional ones. H1 assigns eleven losses to unresolved runs and compares with the smallest block mean among passive, random, stratified and rotation. It does not use elapsed time. The counter policy maximises the smaller side of the candidate split and reports expected elimination under a uniform survivor prior.

|Policy|Unique /256|First candidate correct|Mean extra queries|Median microseconds|
|---|---:|---:|---:|---:|
|Passive, distinct ranks first|252|253|8.12|19.2|
|Uniform random|231|242|7.74|19.5|
|Stratified|216|234|7.64|19.4|
|Fixed rotation|220|238|7.59|20.3|
|Diversity|232|243|7.76|130.3|
|Confirmation|206|229|8.03|27.7|
|Ties first|214|235|7.49|27.8|
|Four-offer disagreement|256|256|5.77|42.0|
|Exhaustive disagreement|256|256|5.13|69.9|

The exhaustive strategy spent median 55.4 microseconds selecting probes. The oracle here is a table lookup. Timing includes initial filtering, selection, acquisition and updates, excludes common precompilation and schedule preparation. A cheap measurement favoured simple schedules on latency. The smaller pool offered a useful compromise.

## Applicability

The learner receives features and audited agreement with a prior prediction. It tests every coordinate in both directions, retaining all separating cuts and abstaining between observed bounds. True coordinate, sign and threshold are withheld. This is a supervised restriction on empirical correctness. It does not infer units, frame meanings or topology from nothing.

Across 4128 monotone tests unrestricted use would give 2016 errors. The inferred cuts prevented all 2016 while retaining 1934 of 2112 valid cases. Direct truth is the evaluator ceiling. Total abstention would discard all valid cases. Valid coverage reached 98.15% dense, 99.29% reversed and 77.27% sparse. Sparse learning retained zero of 96 valid near-boundary tests. Outside the sampled magnitude range the synthetic monotone law continued and the inferred cuts succeeded. On interior exceptions and hidden effects no cut was usable, excluding 480 and 989 valid cases respectively. Median induction took 19-24 microseconds on the monotone panels. No general guarantee outside sampled conditions.

## Evidence independence

Counting selects the first compatible rule on 26 rows. The stricter gate excludes known derivatives, deduplicates visible roots and requires uniqueness, at least ten ranks, ten verified roots and ten rank/signal clusters. In these panels the rank condition already implies the cluster count. H3 cannot attribute the improvement to similarity detection. Fresh independent but tie-free observations covered ten ranks yet left ambiguity. The clean broad explicit control always passed. Missing provenance blocked even clean support. Partial metadata sometimes sufficed. Machine-recorded origin remained available in every arm.

The false-source sensor attack passed the gate incorrectly in every block despite a similarity warning. A genuinely independent quantised sensor also triggered that warning. With falsely unique roots the invisible shared-source panel had the same observable content as the independent control. No classifier using those observations can reliably distinguish the two. Treat warnings as reasons to investigate. Mean assessment times by panel are in quality arrays following count error, gate error, support, warning and observed ranks.

## Forgetting and revision

A previous and new rule differed on one to three ranks. Future observations deliberately missed all changed ranks. Six observation pairs per policy, same shuffled input order. This favours preserving contradictions. It does not model arbitrary demand or missing archives.

|Retention|Clean unique recovery /32|One flipped label /32|
|---|---:|---:|
|Random|6|4|
|Representative distinct|7|5|
|Confirming|0|0|
|Contradictory|22|1|
|Tied boundaries|6|6|
|Rare|22|15|
|Distinct contradictions first|23|16|

The last strategy and representative control both took median 27.1 microseconds clean including refit. Contradiction-only retention produced 28 inconsistent noisy fits. Rare retention made one wrong unique identification. No universal preference follows.

The post-hoc six-byte ceiling counts logical payload alone. Two 13-bit presence masks in four bytes, with or without two archive pointers, recovered 32/32 clean and 0/32 noisy with one wrong singleton. Batch majority encoding recovered 28/32 noisy with one wrong singleton. It has the full archive during compression. The linked pointers were stored but not consulted. These summaries do not replace evidence identity, counts or an immutable archive. Strategic encoding in that follow-up used preselected observations and excludes selection cost.

The [revision control](../experiments/a41_memory.py) recorded established, refuted, superseded and restored prior-scope versions linked by parent digests. A separately declared regime change and fresh complete checks made replacement possible. The original contradiction remained recorded. All 32 R4 indices revoked on withdrawal and rebuilt successfully. Median end-to-end 1.55 ms including Python, IPC and repeated fits. R1 build, service over 13 queries, revoke and rebuild medians 105.5, 7.6, 4.15 and 84.45 microseconds. This is an archive replay with an external scope decision, not autonomous change detection.

## H5 | Path dependence and competing explanations

Four-query exploratory horizon. On initially tie-free histories, confirmation identified the target in 10/32 cases despite guessing it first at the end in 31/32. Reversing candidate order reduced those figures to 7 and 7. Random identified 17, diversity 24, mixed 25 and disagreement 32. All full sets recovered after complete forced exposure. Starting from only two observations, disagreement identified 7/32 within budget. The six random initial observations called balanced are not quota-balanced.

Best-only pruning stopped immediately on a false singleton in all tie-free runs. Further evidence emptied that set. Four earliest candidates happened to retain the true rule in all runs, while the diverse four retained it in 21. This depends on a fixed target and enumeration order. At one byte per candidate ID the full catalogue needs up to 116 bytes or a 15-byte bit set before metadata. Do not confuse uniqueness after pruning with identification in the original space. Insertion-order matched clones and live A1 acquisitions agreed with simulated choices throughout. The live tie-free counter arm took median 217 microseconds vs 23 simulated. These are controlled feedback sequences and actual A1 label executions, not independent physical events.

## H6 | Composing validated components

Six components learned from full ordinal coverage and validated on separate records repeating ranks. Reuse searched 72 ordered pair/join candidates vs 26,912 flat combinations. The target chose two members of the available bank, so this is a favourable reuse case. Both languages receive two three-channel projections of a four-channel input and AND/OR. Test labels never enter selection. The flat comparator enumerates pairs of A4 programs rather than synthesising arbitrary primitive syntax.

With 48 training and 27 held-out order types, reuse identified a unique function in 27/32 vs 12/32 flat. First candidates scored 860 vs 858 of 864 in shadow scoring. Ambiguity permits errors and cannot authorise release. Marginal median search was 8.95 microseconds vs 2541. Component construction cost 891 microseconds, shared projection setup 1475 and protected child evaluation 370. Parent joins run in the controller. Withdrawal left a training-compatible replacement in only 5/32 cases, median search 254 microseconds. This tests removal by re-search. It does not establish safe substitution or a general capability registry.

## H7 | Is another observation worth buying?

Numerical probes solve a known four- or 72-dimensional mixing system with residual checks, recovering synthetic rank inputs. They model acquisition work, not real sensor noise. Separate calibration medians 22.45 and 48.60 microseconds. Goal agreement stops when all remaining explanations give the same requested answer. The one-step value rule charges probe cost against expected avoided fallback under a uniform survivor prior. The primary service control independently solves every request. Mean microseconds for the full decision and fallback sequence follow.

|Condition|Direct|Continue splitting|Goal agreement|Cost-normalised split|One-step value|
|---|---:|---:|---:|---:|---:|
|Eight requests|392|329|215|186|163|
|Restricted offers|325|398|364|379|317|
|Single request|41|278|179|130|147|
|Corrupted labels|331|283|178|146|139|

All clean service decisions were correct. Under corruption the four investigatory arms made 5, 5, 8 and 8 wrong decisions respectively vs zero direct. These cost differences are not quality matched. Under restricted access, 11 goal runs stopped at agreement with ambiguity remaining, one identified the full rule and 20 fell back. One-step value deferred on all low-demand trials but still incurred decision overhead. No error penalty is silently folded into latency.

**The repeated goal changes the recommendation.** A separate [matched replay](../experiments/a41_sensitivity.py) checks target, initial ranks, goal and matrix sizes, then shuffles five rounds. A first replay attempt failed its seed check before scoring. Including the generator's extra offset fixed the mismatch. Across 5120 answers, mean block medians were 28.3 microseconds for direct evaluation once plus reuse, 108.6 for value-based selection, 125.6 for goal agreement and 215.9 for repeated direct service. Use exact caching when the input is unchanged and safe to reuse. No new independent sample was collected.

### Physical supplement

Gross E1 CPU-package windows >=180 ms across complete catalogue sweeps. The numerical arm starts empty, with a ten-query limit and a fixed expensive rank schedule. Passive and rotation use the same presentation order here. One window per policy, no attribution to a process or entire machine.

|Policy|Correct / attempts|Wall / CPU microseconds per attempt|Package mJ per correct identification|
|---|---:|---:|---:|
|Exhaustive|580/580|416 / 404|11.50|
|Price-weighted|464/464|480 / 471|9.50|
|Passive|264/464|451 / 438|12.97|
|Rotation|264/464|428 / 438|15.04|

Energy includes failed trials. Variation between identical presentation orders argues against ranking close energy estimates.

## External panel and recommendation

After excluding 736 consulted CLEVR groups, 320 fresh groups supplied shape counts. Excluding ties left 52 initial examples and two compatible explanations. First candidate 158/192. A manually selected equality from a 32-scene pool plus 32 separate checks resolved the ambiguity, 192/192 with 34 ties. This combines a targeted example and more validation. It does not isolate the example's causal effect. Neither raw question understanding nor perception was tested. No fresh pinned DocLayNet groups, no unsupported SCAN interpretation.

Proceed to E4.2 with CPU-only, hardware-optimised and text-only structured-scene comparisons. Preserve error, abstention and resource reporting as separate axes. Before broader adoption, test hidden regime changes, trusted acquisition costs, unknown primitives, wider contexts and less favourable component banks. No production mechanism or language implementation was added.
