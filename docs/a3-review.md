# A3 + R2 | Which route follows the history?

**Decision.** Keep the independent compiler. Experience changed which protected graph ran, but the search repeated work that was already cheap. The strongest evidence for history dependence comes from swapping the store. Random histories also diverged frequently. This study cannot establish that specialist experience improves decisions.

## Reproduce and inspect

Read the [registration and pilot freeze](a3-protocol.md). Base eeb9600, registration cbccbcb, release study b05ef97. On Windows with the M4 Python environment and prepared B1 CLEVR and DocLayNet caches, run these from the repository root. Use a fresh number throughout for another study. Resume only with identical inputs and worker. Review checks saved parts against the assembled record. Keep raw data under target.

```powershell
cargo build --release
target/release/ami a3 pilot
target/release/ami a3 run 1
target/release/ami a3 review 1
target/m4-env/Scripts/python.exe experiments/a3_audit.py 1
target/m4-env/Scripts/python.exe experiments/a3_alloc.py | target/release/a3-alloc
target/release/ami a3 compare 1 2
target/release/ami memory explain 1 2 numerical
target/release/ami transfer trace 1 14 relational
target/release/ami transfer validate 1 31
```

Index 2 in block 0 yields true through geometry for spatial and reachability for relational. Index 14 exceeds the chain extent and relational uses order. Index 31 fails dimension validation. Indices 0-44, optional --block 0-31. These are historical views. Search and related expose representative candidates and distinct support, map shows the chosen permutation, execute returns the recorded answer. Trace reconstructs source examples from the seed. The delta is for all 45 requests including refusals. A missing rejection on a later candidate does not establish it was tried. Failed solves preserve a reason but no partial candidate list.

[Aggregates](a3-measurements.json) include the raw SHA-256, external manifest hashes, cost distributions and route counts. [Independent audit](a3-audit.json) rebuilds truth by graph closure, incidence, interval and membership checks, verifies mappings, budgets, source exposure, method outcomes and swap controls, then reconstructs the four point estimates. It shares the task generator and records. This is a second implementation of scoring by the same investigator. Run 1 took 11.07 s and produced 6,487,984 raw bytes. Intel Core Ultra 9 275HX, 24 logical CPUs, 31.4 GiB, Windows 11 build 26300, balanced power, Rust 1.100.1, Python 3.12.

## Primary tests

32 paired blocks, seeds 98300-98331. Three shuffled 1200-call batches per timing arm. The unit of uncertainty is a regenerated history and panel, even when all twelve shared targets agree. Four thousand whole-block bootstrap draws with seed 98399 give Bonferroni-adjusted 98.75% percentile intervals. Percentage points except H2.

|Contrast|Mean|Interval|Required|Decision|
|---|---:|---:|---:|---|
|H1 structural minus identity hit at three|72.75|70.12 to 75.00|>20|Supported|
|H2 marginal wall saving vs compiler|-217.22%|-222.62 to -209.66%|>5%|Rejected|
|H3 excess specialist disagreement|12.50|0 to 28.13|>20|Inconclusive|
|H4 increase in donor agreement|100|100 to 100|>50|Supported within design|

The zero-width interval reflects no variation under deterministic replacement. It gives no guarantee on new populations. H1 uses an easy identity baseline. In 800 balanced unfamiliar queries, typed lookup hit 26.50%, tag matching 44.13%, identity zero, constrained scan and hybrid both 76.13%. Structural precision and recall at three were 57.25% and 52.08%, versus 62.71% and 58.79% for hybrid. Ranking arrays give hit, precision (missing slots score zero), recall over applicable recipes, reciprocal rank, number of proposals, invalid proposals and reuse. Coarse tags produced 2.97 invalid proposals per query. Hybrid still proposed extent-incompatible chains. Search can continue past rank three. A miss can compile successfully.

## What transferred

- Levels 0 and 1 passed identity replay and value rebinding on actual source examples separately from the panel's two familiar controls.
- Levels 2 and 3 include new labels, permuted slots, local frames, cm/mm and s/ms. No inferred conversion between incompatible frames.
- Level 4 covers new instances and contexts within supplied relations, including dependency graphs, time and entitlement. The four alternative representations solve one shared closed interval predicate. Unseen semantic families and discovery of the predicate itself remain open.
- Level 5 includes two-axis recomposition and a tight operation budget. Level 6 combines time, dependency and membership or a bound and dependency. The problem supplies the decomposition into conjuncts. Autonomous decomposition and novel abstraction remain unsupported.

Across eight restored populations per block, 7,936 valid answers matched the independent evaluator. 5,607 reused at least one source procedure and 224 reused multiple clauses. All 3,584 invalid presentations refused, including deceptive dimensions, frame, stale revision, open boundary, orientation, ambiguous incidence, duplicate evidence, unsupported currency, malformed graph or clock and insufficient budget. Repeated presentations are correlated. The independent compiler also solved every valid case. No measured gain in coverage, no accepted harmful transfer in this suite, substantial wasted effort.

## Strategy and memory

Each populated history contains 24 closed examples plus two each of path, clock and membership and six refused examples. Specialist draws weight one route sixfold. Balanced histories use six examples per route. Random histories sample uniformly. On shared tasks, spatial, relational, numerical and logical selected box, chain, order and witness respectively in 32/32 blocks each. Balanced ties and empty compilation both produced box. Random arm counts in that order were 8/9/8/7 and 13/5/7/7. Their disagreement in 28/32 blocks leaves little room to beat the registered 20 point margin.

Only the store changes. Loading the other store changed both recipients to their donor route every time. Reloading a clone, restoring, reversing or keeping just closed examples preserved routes. Clearing or retaining unrelated examples matched empty. Clone and restore both deserialize in the same process. An exploratory fresh worker rebuilt both histories in reverse and reproduced the routes. In all 32 blocks it also tested 36 unrelated records from six additional generated histories with 30 accepted and six invalid exposures. No shared reuse or difference from empty.

Four accepted closed examples retained 87.5% specialist disagreement, a 4096-byte prefix ceiling 96.88%, and a 12 microsecond source-kernel ceiling 100%. Prefixes use opaque keys. These ceilings exclude index and orchestration costs. Equal counts do not equalise acquisition cost. Repeating one source 36 times or mixing four copies with 32 unrelated copies differed from diverse balanced routes in 68.75% of blocks. Duplicate evidence does not get extra votes. The diverse arm also differs in source composition and failure mix. This is no estimate of the independent value of diversity. History effects follow an authored voting rule, with no learned preferences or target feedback.

## Economics

Median and p95 over block medians in ns per successful shared task. The final three columns come from separate descriptive windows of at least 150 ms each on pilot inputs, including controller overhead. CPU covers worker and driver. Package energy is gross E1 RAPL_Package0_PKG counter difference at 3.6e-9 J per picowatt-hour. No process-specific energy, whole-machine total or campaign energy is available.

|Method|Median|p95|Window wall ns|CPU ns|Package microjoules/task|
|---|---:|---:|---:|---:|---:|
|Specialised direct|105.5|112.1|131.8|137.1|5.80|
|Compiler|622.5|633.8|666.5|623.3|19.22|
|Authored slots|652.0|659.3|unavailable|unavailable|unavailable|
|Hybrid|1980.2|2087.8|2150.6|2170.1|57.61|
|Constrained scan|2158.1|2245.4|2427.1|2253.6|147.70|

Compiler and hybrid deliver about 1.61 million and 505 thousand calls/s. Median difference is 1358 ns. H2 averages paired ratios. No block had positive marginal savings, so no finite repetition count covered acquisition. The direct kernel is a lower bound. Authored slots exclude human effort. Short energy windows, process scheduling and background package activity limit energy comparisons, especially the scan. The economy control always compiled after the pilot.

Balanced valid traces averaged 1278/209/176/81/445 ns in search, mapping, composition, planning and execution. Instrumentation is included and phases exclude evaluator checks. Median acquisition, restored panel and lifetime in microseconds follow. Lifetime includes acquisition, snapshot, restore and the 45-task panel. Medians need not add.

|History|Acquire|Restored panel|Lifetime|
|---|---:|---:|---:|
|Spatial|78.45|99.35|281.50|
|Relational|79.05|110.20|296.20|
|Numerical|82.40|116.80|299.00|
|Logical|95.60|136.10|332.05|
|Balanced|82.75|93.45|277.40|
|Empty|14.95|41.45|59.20|

Empty includes worker state replacement. A balanced snapshot took 13,063 bytes. At 10/100/1000/10000/100000 synthetic records hybrid averaged 0.93/1.30/7.69/172/4891 microseconds versus scan 1.03/3.19/51.97/634/10128. One batch per size with only three calls at the largest. One accepted record every thousand starting at zero and every fifth record a shape distractor. These are replicated descriptors with grouped provenance. The index still scans a growing bucket. At 100k, build took 154 ms, reported payload 30.18 MB, snapshot 34.17 MB and [separate allocator](a3-allocations.csv) live requested heap 74.07 MB. One shared query requested 326,632 bytes indexed vs 1,605,032 scanned and 760 compiled. Requested bytes exclude allocator metadata and are neither RSS nor peak memory.

## External evidence and recommendation

On 192 disjoint CLEVR validation images, the fixed positive existential grammar projected supplied scene attributes into finite membership queries. Both supported questions reused a synthetic inventory procedure correctly. The other 1,918 were unsupported, so overall success was 0.104%. The privileged B1 supplied-program control solved 1,920/1,920. No program or reference answer entered retrieval. Scene annotations and vocabulary are supplied and template independence is unknown.

On four remaining DocLayNet test documents, 97/97 first-two-box centre checks agreed with supplied geometry at centipixel resolution, none excluded. A post-hoc class count found **zero positive examples**. Always answering false ties this score. This tests annotation compatibility only. SCAN and GSM8K lack an independent interpreter here. No image recognition, broad language understanding or external economic advantage was demonstrated.

Proceed to M5 + R3 with expensive repeated work, changing demand, balanced outcomes and a simple bounded cache. Require net savings after validation, storage and invalidation. Keep E4.2 independent. Reserve invented abstractions, acquisition and remote exchange for A4 + R4, M6 + R5 and R6. No production changes.
