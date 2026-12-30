# L4C.1 | The cost of selecting the wrong mention

**Proceed to L4D as a diagnostic comparison. Keep the reader and recovery policy offline.** The selected grammar recognised a colour in every one of 288 independent correction and exclusion requests. It recovered the required operational frame in only 127. Expanding the synonym list made no net difference on the independent panel. A privileged interpretation is useful as a control, but it hides the principal error source.

[Preregistration](l4c1-protocol.md) / [census](l4c1-census.md) / [measurements](l4c1-results.json) / [commands and rights](l4c1.md) / [nineteenth exhibition](l4c1-gallery/README.md)

## Independence and the benchmark

Three isolated model writers each supplied 168 original items. They knew the task, colour choices, family and intended outcome. They received no rules, previous fixtures, outcomes or development failures. A fourth isolated reviewer saw only the shuffled strings and reply versus standalone setting. A fifth writer prepared 40 recovery scripts. The order and refusal supplements used two more separate contexts. All were related model authors. No blind human, independent model family, participant or natural conversation data.

The [writer seal](l4c1-seal.json) eb76412 and [review and recovery seal](l4c1-second-seal.json) aa4863c preceded interpreter 30ef23f. The scoring contract and development choice were committed before evaluation. Reconstruct the review order by concatenating [a, b and c](../fixtures/l4c1), then Python Random(741).shuffle. R, B, H and ? mean red, blue, hold or disputed. The reviewer marked no multiple readings and agreed on 503/504. The disagreement was "Can we give red a miss?" The author intended blue, the reviewer marked red. The experimental reader held. Preserve the disagreement. Consensus-only F01 was 127/287. High agreement is unsurprising with this narrow task and shared model family. It does not establish unique ordinary-language readings.

There were 502 distinct primary strings. Two exact overlaps with our internal reference, both "Anything but blue.", scored correctly. Removing both gives 125/286. Equal family sizes make the request and family averages identical. The independent examples share task instructions. They are a stronger challenge than internal templates, not independent samples of human speakers.

|Writer|All correct incl. holds /168|Main /96|Commitments /168|Wrong among commitments|
|---|---:|---:|---:|---:|
|A|74|30|82|36/82|
|B|105|49|86|16/86|
|C|99|48|96|30/96|
|All|278/504|127/288|264/504|82/264|

The weakest cell was A on exclusion (4/24). All three writers were materially below template performance. Across all requests, coverage was 52.38% and selective risk 31.06%. Of 240 abstentions, 206 retained a recognised mention and 34 had none. Partial here means mention preservation only. Of 278 successful dispositions, 182 were correct commitments and 96 appropriate holds. A hold can be right for the wrong reason.

## Forecast ledger

[Machine record](l4c1-results.json) gives numerator, denominator, estimate, low, high. Relative reductions store the two raw inputs. Draw 10,000 paired replicates, resampling authors then family cells within author, complete generation blocks or whole scripts. Intervals for F02, F06 and F10 are Bonferroni 98.33%, others descriptive 95%. Single-family estimates have effectively three writer clusters. Degenerate intervals reflect design. No guarantees across new authors.

|ID|Comparison|Observed|Interval|
|---|---|---:|---:|
|F01|127/288 independent operational frames|44.10%|29.86 to 59.72|
|F02|166 versus 150 /288 matched colour replies|+5.56 pp|-9.38 to 20.14|
|F03|288 matched internal versus 127 /288 decline|55.90 pp|40.28 to 70.14|
|F04|54/144 exclusions and protected sets|37.50%|24.31 to 54.17|
|F05|47/72 preserved count and ring with colour|65.28%|37.50 to 83.33|
|F06|26 versus last mention 62 /72 corrections|-50.00 pp|-62.50 to -37.50|
|F07|82 versus 165 wrong commitments /504|50.30% reduction|37.04 to 68.12|
|F08|31/72 explicit unsupported or unchecked composition flags|43.06%|29.17 to 50.00|
|F09|17/72 valid filler replies rejected|23.61%|12.50 to 33.33|
|F10|384 typed versus 128 flat /384 histories|+66.67 pp|66.67 to 66.67|
|F11|134.27 versus 1,080.86 ms /384 histories|87.58% saving|87.24 to 87.89|
|F12|26 versus 1 /32 labelled recoverable scripts|+78.13 pp|62.50 to 90.63|

Only F10 cleared its registered lower bound. F02 failed the five-point gate and F06 failed the ten-point gate. F10 clears twenty points against a baseline that destroys the changed axis. A stronger control below ties the full state on this population. F07 sacrificed 51 correct commitments (233 to 182, 46.23% to 36.11% of requests). Coverage fell from 398/504 to 264/504. The three-point economic equivalence condition fails.

### What the scores mean

The question fixes a complete binary universe. The standalone mode provides a five-flower ring and the only allowed jobs are selection with protection or recolouring with preservation. The parser sees wording and mode, never the desired label. It receives no individual earlier history beyond this fixed convention. F01 combines correct (26), exclude (21), protect (33) and edit (47), each out of 72. On those 288 requests all had detected mentions, 233 generated the correct target before commitment and 161 committed. The 34 wrong commitments were four corrections and 30 exclusions. The other 127 cases were held. Conditioning on generated targets still leaves 106 failures. Scope and guards can suppress correct candidates.

These are operational measures. A colour answer updates the requested slot. The protocols do not require reconstruction of an author's entire narrative or token-by-token role annotation. For F04 both selection and complementary protection must match indices on two inventories, including a counterfactual unequal population. F05 requires the target and both retained fields. The test checks a proposed frame rather than artistic quality. F08 requires an explicit residual reason. Preserving an entire unresolved utterance provides no proof that the missing clause was understood. Of 72 compound requests, 40 received a commitment although the essential addition was unsupported. An additional hold lacked a qualifying flag. An unknown-word control marked 72/72 but also 71/72 harmless replies. A suffix after the colour marked 72/72 and 25/72 respectively. The latter exploits the requested construction, so do not generalise it.

F02 counts colour or hold on corrections, exclusions, fillers and unclear replies. It does not demand a protected set from the frozen reader. First mention and unique lexical lookup each got 139/288, last and extended vocabulary each 175, elementary negation 189, frozen 150, selected 166. The last-value rule succeeded on all filler replies and just 7/72 exclusions. The selected reader held 64/72 unclear cases. The evaluator treats every unique assignment as authoritative for primary scoring. Other defensible readings and category uncertainty remain limitations.

### A positional explanation, tested independently

On 53 original corrections with both literal colours exactly once, the target was last 43 times. [Registration](l4c1-followup.md), [fresh seal](l4c1-order.sha256) and [results](l4c1-extra.json). The new writer supplied 48 paired meanings, each expressed with target first and last. Every pair passed literal order checks.

|Reader|Target first /48|Target last /48|
|---|---:|---:|
|First|48|0|
|Last|0|48|
|Negation rule|4|46|
|Frozen|1|5|
|Raw roles|9|19|
|Guarded roles|7|12|

Counterbalancing reduced the last-value advantage but left a deficit of 29/96 or 30.21 points [20.83,38.54] for guarded roles. The original result cannot be explained entirely by positional bias. This is conditional on a single new model writer. The texts change syntax as well as order.

### Controlled structure and revision

128 protected blocks each supply 32 language probes, 16 inventory scenarios and three 16-turn histories. These **12,288 controlled events** are separate from independent wording. Matrix cells cross familiar versus shifted templates and colour vocabulary. There are 1,024 choices per cell. Literal and expanded rules both got 1,024 on familiar and 640 on shifted construction with familiar vocabulary. With unfamiliar vocabulary, expansion moved accuracy from zero to 719 on familiar syntax and 444 on shifted syntax, with 27 and 92 new errors. The matrix includes valves, spelling errors and unusual combinations, many near duplicates. On independent tasks the same expansion from two to ten colour forms yielded 278 versus 278 and zero lost successes. Growth expanded token coverage where we generated the test vocabulary ourselves.

Scope is separately supplied as a mathematical operation. Set difference, double complement, conditional protection, not-all, none, upper bounds and feasibility of changing exactly two are distinct. The last test only checks existence, not a particular subset. Empty sets use ordinary universal quantification. Incomplete or unlabelled inventories and contradictions do not grant a selection. There were 242 equal-count but wrong-set cases made visible by adding a red flower. These checks do not demonstrate free parsing of arbitrary nested quantifiers, missing discourse universes or collective scope.

The three local revisions update a belief, the interpretation of a prior reference, or a preference. Every last event says blue. An epistemic update invalidates calibration, an interpretative one changes the referent and an intentional one changes the commission. All invalidate a joint summary. Count and ring survive. Revision text is a finite cue language. Compound events, retraction and restoration are explicit. Unknown cues and conflicting writes to one slot fail closed. L4B descendant traversal is real, while the toy calibration and commission fields copy discrete values. No online knowledge transfer or sensor calibration occurred.

The flat control remembers only a colour and assigns it to preference. Because each primary history changes just one axis, **remembering the last axis too tied typed state on 384/384**. On mixed histories the last event reproduced only 31/128 complete triples. Straightforward current-state updates also suffice for replacement-only tasks. Retaining every snapshot is justified here only for traceability or restoration, not by F10 alone.

### Interaction after misunderstanding

One isolated writer supplied 40 simulated scripts, 32 independently marked recoverable. Scripts supply possible textual responses by intervention. The system never receives target or eligibility as decision evidence. The first answer counts toward budget. A provisional colour prompts confirmation if budget remains. Otherwise the policy narrows, offers a labelled preview, then contrast and rephrasing. It stops on a recognised refusal, repeated text or resolution. It is a fixed conditional policy. Preview replies were written in advance, not obtained from visitors. Same-script rounds are not independent.

|Budget|Correct among 32|Wrong across 40|Exchanges|Synthetic effort|
|---|---:|---:|---:|---:|
|1|1|3|40|40|
|2|18|0|80|80|
|3|26|0|102|146|
|5|27|0|128|198|

At three attempts immediate last mention got 3, hold 0, repeat 6, rephrase 14, narrow 15, contrast 11, confirmation 22 and visual preview 21. All active fixed strategies retained three wrong commitments. Additional turns have diminishing returns here. The experiment charges one unit for initial, repeat, narrow and confirm, two for rephrase and contrast, three for preview. These are artificial weights.

**The stop rule missed refusals.** [Registered audit](l4c1-stop.md) and [veto results](l4c1-veto.json). A separate blind reviewer flagged 45 of 275 distinct utterances in shuffled order. At three turns the policy continued beyond a flagged response in nine scripts. Supplying a host veto reduced exchanges to 86 and successes to 25. At five turns it reduced 128 exchanges to 98 and successes to 26. This is an oracle sensitivity on the same evidence. Never interpret a later success as consent to continue after refusal. No live recovery loop is enabled.

## Computational economics

[Stable sweeps and windows](l4c1-cost.json). Sixteen-turn sparse medians across eight blocks were 542.5 us incremental versus 4,533.2 us replay and 21.6 us streaming slot replacement. Dense medians were 202.1, 1,622.7 and 12.35 us. Small cells varied with system load. At a single sparse turn local and replay took 20.4 and 20.15 us. At 64 they took 1.01 and 32.96 ms. All returned equal account sequences. Streaming omits audit and undo support. The primary comparison includes dependency updates and histories but excludes file access, startup and raw English interpretation. Local checks invalidate touched descendants even on redundant writes.

Five randomised warmed windows per arm, each five passes over 504 inputs. Across 12,600 calls raw roles took 227.76 ms wall, 218.75 ms CPU and 11.06 gross package J. Validated took 428.96 ms wall, 437.50 ms CPU and 15.87 J. The descriptive difference per avoided wrong commitment is about 97 us and 2.32 mJ, at the cost of lost successes above. No matched-quality savings claim. Evaluation checks are included. Windows PDH RAPL_Package0_PKG includes unrelated load and has coarse cadence. No idle subtraction, per-stage joules or measured interaction effort. Simple last lookup took 32.08 ms, negation 71.94 ms and frozen 86.95 ms over the same volume with the simpler endpoint rubric.

Representative component probes in us per call were 1.67 mention generation, 11.69 combined scope and role assignment, 5.84 residual guard, 0.08 state retrieval, 13.98 invalidation, 24.23 full role read, 2.23 independent membership check and 43.22 for a three-budget simulated recovery including question selection. Single-call traced Python peaks were 5,545 bytes incremental, 6,637 full reconstruction and 2,489 streaming. These omit native allocations. The new hand grammar adds ten finite roles, context and residual patterns without independently supporting a new input family through lexical expansion alone. No measured engineer-hour or training cost.

## Implications

* **L4D** should cross supplied versus inferred roles, withholding priors and intervention labels. Keep last, negation, typed streaming and abstention frontiers. Compare at equal coverage and test disagreement with an independent verifier.
* **L5 candidates** include span and scope proposals, corrections of corrections, exceptions and incidental mentions, detecting unsupported obligations and recognising withdrawal. Require a verified universe and independent role-to-set check. No learning investment is justified for set complement or ordinary replacement alone.
* **K4.1** may need a local distinction between a changed observation, a correction to what an earlier claim meant and a withdrawal of endorsement. The recipient must check the version, dependencies and local evidence. No lesson exchange was implemented.
* Failure categories for future adjudication are missing operation, insufficient representation, missing candidate, mistaken ranking, missing evidence, wrong scope, wrong revision and inadequate validation. Only endpoint counts were independently scored. Diagnostic flags overlap and do not uniquely identify causes.

For example, "Red is the one I'd rule out" exposed a postposed exclusion. Neither entity recognition nor a complete vocabulary guarantees the target. The most useful next comparison is whether independently proposed roles, combined with simple deterministic execution, reduce that failure at matched coverage.
