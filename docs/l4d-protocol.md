# L4D/1 | Registered after census and synthetic placement pilot

[Census and rights](l4d-census.md). No inspection of held-out requests before solver freeze. Five isolated related-model authors each receive the same ten task boundaries and assigned labels, six examples per label per writer. 1,200 synthetic natural-language tasks. Separate blinded model adjudication sees shuffled wording, task context and response options only. Preserve disputes. Primary label is the assigned goal. Report consensus sensitivity. No human estimates. Private material, unknown scripts and external inference forbidden.

## Design

* All writers cover arithmetic on positive X,Y, converting X metres, counting relative to a star, directed graph reachability, five-lamp arrangements, ink corrections, protection, short dialogue, withdrawal and nonwithdrawal. Present the task type to all providers but pool both conversation-control families into one eight-way task. No family cue about whether to stop. Each writer x family x label cell is shuffled independently by a seeded RNG (751). First two items per cell enter the Qwen comparison, 400 protected requests, paired across routes. Development uses 40 internal reference templates plus public controls only. Freeze policies and sample manifest before unsealing. All 1,200 receive deterministic evaluation. All labels remain evaluator-only. Stop on integrity, placement, data or replay failure, no efficacy stop.
* Use installed Qwen2.5 Coder Instruct GGUF Q4_K_M 494M and 7.6B E4.2 pins with [pilot](l4d-pilot.json), Ollama private loopback, cloud disabled, no new downloads. GPU 99 requested layers, CPU zero for small supplemental first 40 stratified cases. Eight threads, 4096 context, batch 512, temperature zero and seed 112000. Timed one-code typed translation, list of four constrained proposals allowing repetition, matched internal single and standalone task answers. Numeric answers computed by the standalone model on supplied inputs. For nonnumeric requests direct returns the requested category. Same vocabulary, no gold program. Additional free-text and counterfactual probes on a fixed balanced 40. Token caps up to 32 single/direct, 64 multi. Warm at session start, separate load. Randomise within case, sequential model blocks. Inspect placement, counts, truncated attempts, server CPU, host peak working sets, gross PDH package and NVML device windows. Keep raw records local. No joint energy estimates. Pilot warm four-code calls about 0.13 and 0.20 s GPU and 0.26 CPU. Budget up to 4,500 calls and 45 minutes of active inference. Resume by content-keyed checkpoint, never replace failed generations.
* Choose strongest deterministic variant and learned single by correct development decisions, ties simpler then smaller. Use strongest development choice for F01 to F05 and F08, F11 and F12. Pick among first valid, plurality and deterministic-assisted four-candidate selection by development hits, tie first. Scope validation uses independent lexical witness checks, no gold. Choose simple task-family route on development, adaptive alternatives by observable disagreement or adequacy. One model-call ceiling per routed request. Report cached counterfactual routing separately with selected generation and actual decision costs, no free extra calls. Never promote. 
* Controlled 160 fresh blocks (seed 770000..770159), 15 faculty channels x seven conditions (clean tie with diagnostic evidence, misleading, missing, stale, contradictory, shared consequence, shared blind spot), 16,800 structured cases. Separate 8 stable blocks at 760000. Compare frozen candidates alone, execution after selection, preselection evidence and revision with one additional observation. Compare single additions, removal and interactions with provenance checks. Explicitly label supplied capabilities, authored projections and internal ceilings. No new independent language claims.
* Retire 256 fresh CLEVR v1.0 validation groups after the 5,167 previously consulted. Order by SHA256 of compact JSON ["L4D",group] then choose one question analogously by question index. Evaluate all with cached existing L2.1/L2.2 weights and translation rules. Keep answers and reference programs outside translation. Evaluate all reference executions and a count-root stratum. Secondary, no model tuning. Historical assets only for regression, including the nine withdrawal overruns. No live questioning. Host veto persists until separate local renewal.

## Forecasts

1. F01 deterministic exact task meaning across all assigned independent cases, report paired subset too.
2. F02 learned single minus deterministic on identical 400 cases.
3. F03 recall of four proposals minus the first of that same list.
4. F04 oracle list recall minus selected operational hit rate on identical lists.
5. F05 preselection evidence minus first candidate on clean evidence-resolvable controlled cases.
6. F06 small single typed executed minus small direct on math, units, space and graph.
7. F07 same small typed plus execution minus large direct on the whole paired mix.
8. F08 one minus wrong after validation over wrong before, also report correct coverage.
9. F09 one minus routed wall over large direct at equivalent quality and coverage.
10. F10 adaptive minus simple conditional task success, same one-call resource ceiling.
11. F11 missed stop requests before host intervention, any stop recognised counts, scope reported separately.
12. F12 matched template single minus unfamiliar single for selected learned interpreter.

Score accepted endpoint matches separately from semantic codes and counterfactual consistency. Wrong code with accidental answer match is never a faithful interpretation. Abstentions and invalid generations fail success. Include failures in cost. Two-sided 95% paired intervals, 10,000 resamples seed 751 over writers and family cells or controlled blocks. Bonferroni 98.33% for F02, F05, F07. Require lower limits above 5 points, 15 points and minus 3 points respectively. For F09 require paired quality and coverage differences within three percentage points including both interval endpoints. Mark incompatible comparisons unavailable. Five related authors and scripted worlds limit inference.

## Rights register, Codex 2026-12-30

|Input|Decision|Release|
|---|---|---|
|Original AMI synthetic writers, adjudications, generator and gallery at subsequent seals|Allow local testing, private checkpointing and original artwork. No training or lesson exchange|Reviewed original fixtures MPL 2.0, original aggregate data and artwork CC0, writing CC BY 4.0|
|Two existing Apache-licensed Qwen GGUF assets at pilot digests|Local offline inference only as in census, no acquisition, fitting, teaching or weight distribution|Original evaluation statistics and AMI-rendered synthetic consequences only. Keep predictions and logs private|
|CLEVR v1.0 image-free release and existing compact AMI bank|Local evaluation under [B1 register](../THIRD_PARTY_NOTICES.md), [publisher](https://cs.stanford.edu/people/jcjohns/clevr/), Justin Johnson et al., Facebook 2017 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)|No raw material, IDs or trained arrays. Retain attribution, link and transformation note with aggregates|
|Earlier AMI 8c5dd79 and prior evidence|Unchanged regression under prior records. No private human data or new external resources|No further rights presumed|

Follow [procedure](experiment-licensing.md). No live recovery, external publication or distillation.
