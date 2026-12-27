# A4 + R4 | Can experience yield a reusable rule?

**Yes within a supplied ordinal grammar. Keep the fallback.** AMI recovered unambiguous rules on 174 of 192 tasks. Rank-based episodic lookup answered more queries correctly overall. A semantic record offered no material speedup over a minimal compiled rule. A particularly useful result was the failure of provenance alone to detect a biased sample.

## Reproduce

Base 6558fc1. [Discovery implementation](../src/abstraction.rs) at 79ea9b9. [Registration](a4-protocol.md) at 8fdb7b7 after development on 105000, before running 106000-106023. [Aggregates](a4-measurements.json) and [post-hoc linked storage](a4-ledger.json). Run 1 took 9.77 s, 123,010 checkpoint bytes. Manifest SHA256 9d3a0b4c3b7fc34b2768ae6f4b3c8fbb1c24fd710a7a1b4ee8434d20f2d633e6. Local Windows 11 build 26300, balanced power, Core Ultra 9 275HX, 31.4 GiB, Rust 1.100.1 release, M4 Python 3.12.

Use the [M4 environment](m4.md) and the prepared pinned B1 CLEVR archive. Keep raw data local. Review verifies local checksums. The R1 integration followed confirmation. Use a fresh number for rebuilt workers. Repeating a consulted panel is replication only.

```powershell
cargo build --release
target/release/ami a4 pilot
target/release/ami a4 run 2
target/m4-env/Scripts/python.exe experiments/a4_audit.py 2
target/release/ami a4 review 2
target/m4-env/Scripts/python.exe experiments/a4_ledger.py 2
target/release/ami semantic list 2
target/release/ami semantic evidence 2 2
target/release/ami abstraction inspect 2 2
target/release/ami abstraction revise 2
target/release/ami abstraction trace 2 --history restricted --policy counter
target/release/ami a4 compare 2
```

Views are historical. Use --block 0 through 23. List gives task order. Inspect, explain, validate and discover show the same decision receipt. Evidence regenerates the scoped episodes. Revise shows the lifecycle of a different, deliberately incomplete sample. Trace exposes a sequence of probe, prediction, observed answer, remaining classes and empirical status. Compare returns median lifetime ns. A provisional or empirically validated candidate may be ineligible for release.

## What was discovered

The researcher supplies exactly three ordinal channels, a consistent channel correspondence within each problem, transformations into common units, a task partition, and a grammar. The search observes values and Boolean outcomes. It receives no family ID, answer program or target labels. It tries each directed strict and weak comparison of distinct channels, optionally combining two by AND or OR. Deduplication on all three-rank assignments leaves 116 distinct truth functions. Every possible ordering and tie pattern of three numbers occurs there. Single comparisons precede composites. Surviving candidates are equivalence classes within this finite grammar.

The engine fits 28 events and checks a frozen first survivor against ten separate roots through A1. A failed candidate is refuted, never silently replaced using validation answers. A unique consistent, empirically validated class can answer through the protected planner. Inspection can also execute shadow candidates in isolation to measure mistakes. Unknown scope, mixed dimensions, wrong frame, unsupported unit, stale revision, duplicate channel and excessive magnitude all fail before inference.

The new capability is selecting and instantiating a formula from examples. It does not invent syntax, infer meaning from names, define its own task boundaries or prove that a real domain obeys the formula. Source and target scorers are distinct implementations by the same investigator. Neither unseen mathematical families nor independent human authorship were tested.

## Confirmatory decisions

24 paired blocks. Eight families, their repeated queries, histories and timing rounds stay together. Joint 10,000-draw bootstrap with seed 106900 and two-sided 98.75% percentile intervals. Gates as registered. Uncertainty concerns generated instances on one machine. The investigator implemented a [second scorer](../experiments/a4_audit.py) that enumerates the truth tables separately, checks versions, coordinates, rank baselines and decisions and reproduces the four estimates. It shares the generator and measurements.

|Test|Mean|Interval|Required|Decision|
|---|---:|---:|---:|---|
|H1 correct released coverage|90.63%|86.46 to 94.79%|>80%|Supported|
|H2 excess correct coverage vs ranked episodes|-4.75 pp|-8.62 to -0.93 pp|>3 pp|Rejected|
|H3 semantic saving vs compiled rule|0.31%|-0.40 to 1.08%|>5%|Rejected|
|H4 reduction in contaminated false acceptance|100 pp|100 to 100 pp|>30 pp|Supported under attack design|

### Generalisation and risk

All 6,264 released answers were correct. Abstentions cost 648 of 6,912 opportunities. The 1,344 invalid presentations all refused. Shadow execution of every first candidate would have made 63 mistakes. Rank lookup canonicalises channel order and ties and uses three-neighbour voting for unseen patterns. It answered 6,592 correctly across all queries, including 5,998 of the 6,264 released subset. Raw three-neighbour retrieval answered 4,598 correctly. Direct literal lookup has no matches because source and target magnitudes are disjoint. Comparing all-query accuracy mixes errors and abstentions. When an error costs more, the coverage decision can change. No such tradeoff was fitted.

|Context|Unique validated tasks out of 24|Ranked answers correct out of 864|
|---|---:|---:|
|Temporal strict precedence|24|813|
|Capacity within budget|24|818|
|Calibration equality|24|806|
|Closed containment|17|797|
|Distinctness|24|822|
|Outside bounds|21|818|
|Strict ordering|18|860|
|Logical alternatives|22|858|

Of 18 withheld tasks, eight failed checks, one lacked both training classes and nine remained ambiguous. Levels 0-2 cover repeated evidence controls, parameterisation, renaming, slot permutations and equivalent units. Levels 3-4 have bounded evidence for relational transfer from synthetic numbers into new typed contexts and count equality across external attributes. The graph control translated order into reachability on directed successor paths (1,209/1,209). On branching trees the same rule made 269 mistakes in 1,209 shadow queries. A researcher-supplied topology condition prevented release. No autonomous discovery of topology, arbitrary geometric transformations or causal inference. Combining supplied comparisons does not demonstrate levels 5-6, composition of discovered abstractions or hierarchical abstraction.

## Independence and revision

Every contaminated history has two independent observations and twelve replayed, correlated, derived, predicted or self-selected consequences. Each channel gave 24 wrong empirical acceptances under row counting and zero with root and origin filtering. This test deliberately puts true evidence below the count gate. The zero-width interval does not imply perfect provenance detection outside the generator. Origin and root are trusted declarations. A false declaration or hidden common cause can defeat them.

All 24 independent but tie-free controls produced the same wrong empirical acceptance with either policy. Strict and inclusive order coincide away from equality. In every revision test a held-back equality refuted the strict candidate. Reclassifying that observation as training evidence and acquiring a different equality check yielded inclusive order. A conflicting label for the same input then made the training system inconsistent. A summary retaining all surviving classes recovered the revised set in 24/24 append-only cases. A winning formula alone does not retain alternatives. Removing evidence can restore discarded alternatives and needs a rebuild.

### H5 and the feedback loop

Exploratory, no confirmatory gate. Matched initially balanced, accidental and tie-free histories with the same hidden inclusive relation. In each of up to twelve steps the policy chose from simulated opportunities, A1 actually executed the candidate, the evaluator then supplied an independently computed label, and the Rust learner refit. A prediction is never used as its own label. Only the replay control reuses an earlier source. The new query distribution can still be biased by the candidate. This is an endogenous selection loop inside a synthetic environment. There was no physical sensing.

Restricted history results. Correct means zero errors on all 27 rank assignments for the final proposal, independently of release. Cost includes initial fit, selection, acquired labels, IPC, protected prediction and updates. It excludes final evaluator scoring and pre-generated opportunity pools.

|Policy|Correct out of 24|Mean new queries|Median elapsed ms|
|---|---:|---:|---:|
|Passive|24|12|2.042|
|Prefer predicted positives|5|12|2.008|
|Equal rotation|24|12|2.016|
|25% exploration|18|12|2.050|
|Diversity|24|12|2.850|
|Pool disagreement|24|1.21|0.316|
|Full disagreement search|24|1.08|0.297|
|Replay|0|12|1.983|
|Decline|0|0|0.155|

The balanced initial history stayed correct in all arms. Accidentally correlated examples produced the same final correctness counts as restricted exposure. The apparent persistence depends on ordering strict before weak and on which candidates are proposed. The two biased settings are related controls, not independent discoveries.

Only disagreement policies originally stopped at uniqueness. Post-hoc, truncating every recorded path at first uniqueness gives passive 23/24 unique with 3.58 queries and median 0.609 ms, equal rotation 22/24 with 1.92 and 0.300 ms, exhaustive disagreement 24/24 with 1.08 and 0.296 ms. Correct proposals and unique identification are different. Rotation visits an equality immediately. The cheap oracle, small version space and inclusion of disagreement suggestions in every fit limit economic generalisation. Decline was fixed, not a learned value estimate.

## What did retention buy?

Mean cold lifetimes in microseconds from three shuffled rounds per block. All methods consume canonical inputs and use the same protected A1 execution. Prepared source acquisition is outside these kernel times. Compiled keeps the winning program. Semantic also keeps the fitting receipt. Combined copies the source archive too. Manual is privileged and excludes author effort. Fresh repeats discovery on each request. The catalogue is constructed once per worker.

|Requests|Fresh|Compiled|Semantic|Combined|Manual|
|---|---:|---:|---:|---:|---:|
|1|10.54|10.12|10.16|16.32|0.73|
|24|249.38|27.60|27.60|34.16|17.77|
|240|2423.53|187.54|186.93|195.22|177.96|

At 240 requests semantic averaged 779 ns per success. It saved about 92% against repeated discovery, with no established material payback against caching the formula once. Combined exceeded fresh at one request and beat it by 24. Only these demand points were measured. The A3 hybrid control took median 2084 ns per call on the corresponding shared tasks with its own mapping and bank. Its input and output responsibilities differ. It cannot isolate a pure search advantage.

The eight-task diagnostics separately give median 126.8 microseconds to generate both sources and evaluator panel, 21 to fit, 27.1 to answer 36 queries and 448.8 for Python neighbour lookup. Do not compare Python to Rust as a controlled algorithm speedup. Economics arrays store mean, median, p95 and total ns across block medians. Median receipts store source, receipt and rule bytes followed by fit, generation, execution and neighbour ns.

### R1 integration after confirmation

Median compact JSON sizes were 7632 bytes for 38 episodes, 693 for a fitting receipt and 103 for the formula. This omits external evidence storage. In the [linked implementation](../src/semantic.rs), 38 R1 source references plus a revocable rule occupied median **10,245 payload bytes** before archiving the episodes. A small rule need not yield a small provenance-preserving memory.

The [follow-up](../experiments/a4_ledger.py) used the same 192 cells. All 174 eligible indices reproduced the same answers and rejected cross-task access. Removing the first supporting link revoked the rule in all 174. Rebuilding without the withdrawn evidence recovered 169 and abstained on five. No archive was deleted. Medians in file order were 120 microseconds panel generation, 512 microseconds end to end including IPC and repair, 10,245 bytes, 74.8 microseconds construction, 25.8 service, 2.6 withdrawal and 79.0 rebuild. These measurements are separate from H3 and cannot establish a causal speedup.

### Physical supplement

Gross E1 package counter windows >=160 ms, pilot-independent synthetic panel, one window per arm. Includes driver and IPC. No per-process energy attribution or whole-system totals.

|Method|Wall ns/task|CPU ns/task|Package microjoules/task|
|---|---:|---:|---:|
|Fresh|10645|9155|495.55|
|Compiled|567|497|19.72|
|Semantic|567|552|32.43|
|Combined|598|581|29.58|
|Manual|515|551|15.78|

Similar latency with different gross energy illustrates why these windows cannot rank the low-cost arms reliably.

## External scope

The B1 CLEVR adapter excluded 480 consulted image groups. From 64 fresh scenes a candidate learned equality of two colour counts in the presence of a third distractor. It represented equality as two opposing weak inequalities. On 192 further scenes using shape counts, it matched 38 positives and 154 negatives. A constant negative would achieve 154/192. The adapter supplied the counts, channel alignment and comparison task grouping. No upstream answers or reference programs entered learning. The target is a new annotation-derived task, not CLEVR question answering. No template independence or perception claim. DocLayNet lacks fresh pinned groups. SCAN and GSM8K remain outside the interpretation contract.

## Recommendation

Keep the minimal compiled baseline, preserve source archives where revocation matters and require explicit evidence about boundaries. Before M6 + R5 acquisition, test proposal-order sensitivity, unaudited common causes, acquisition prices, out-of-grammar tasks, independently authored interfaces and compositional transfer. Keep L and E4.2 separate. Reserve R6 for permissioned exchange and A5 + E5 for scaling. No automatic deployment.
