# B2/1 | What is worth keeping?

[Library guide](b2.md) / [census](b2-census.md) / [registration](b2-protocol.md) / [follow-up](b2-followup.md) / [measurement record](b2-results.json) / [audit](b2-audit.json)

**Cache expensive responses and freeze evaluation membership. Regenerate cheap tasks when possible.** The largest reliable saving here was avoiding work that had already been done. The largest scientific risk was treating a parseable sentence as a verified task.

## Forecast ledger

The original fresh and selective trials used a balanced terminal task, identifying addition or multiplication. No arithmetic answer was supplied to the model. Time includes local process startup of the inference service, loading, SQLite transactions, parsing and scoring inside the controller. No savings estimate uses an incomplete or less accurate replay.

|ID|Observed result|Uncertainty and interpretation|
|---|---|---|
|F01|1 - 1.578 / 12.268 s = **87.14%**|Five replay walls 1.546 to 1.614 s, 86.84 to 87.40% conditional on one fresh run. Identical outcome vector, 20/40 correct, 40 issued.|
|F02|40/40 raw hits, **100%**|Evaluator revision, 40 new scores, zero calls. Exhaustive for this workload.|
|F03|0/27 false hits, **0%**|20 request changes and seven score changes. Fixed negative controls, no population bound. Separate denial and integrity tests below.|
|F04|10/10 committed calls, **100%**|Deliberate exception and connection close, 30 remaining calls after reopening. One interruption point.|
|F05|**721 logical bytes** median per slot|95% group interval 718 to 723. Includes status, author and task metadata, key, scope, rights, timestamp, checksum and parent pointer. Excludes shared raw response, parse, index and physical overhead.|
|F06|128/1,000 = **12.80%**|9.50 to 16.20%. Includes 11 missing slots as failures. Conditional on parsed outputs 128/989 = 12.94%. Closed grammar only.|
|F07|30/128 = **23.44%**|15.00 to 31.50%. Normalised duplicate in the same intention, pooling both checkpoints and strategies.|
|F08|40/500 large vs 88/500 small = **-9.60 pp**|-16.60 to -2.60 pp. Literal compliance and meaning are both required. General semantic superiority unresolved.|
|F09|91/86.833 s vs 16/59.417 s = **+289.18%**|+151.22 to +567.02%. Within-strategy distinct accepted per generation second. Calls include first model load, blocked by model.|
|F10|1 - 4/44 = **90.91%**|40 hits, four new calls, 22/44 correct. Full 44 is the one-call-per-task design, no claim of a timed 44-call counterrun.|
|F11|**Unavailable** at registered minimum|Only six matched intentions vs ten required. All 24 decisions correct in this selected subset. Separate sensitivity below.|
|F12|1 - 7.680 / 11.441 s = **32.87%**|Two changed evidence records, 38 hits vs fresh 40 calls on the same revised public inputs. Same outcome vector and full coverage. Single ordered pair, interval unavailable.|

F05 through F09 use 2,000 percentile bootstrap draws over whole paired intentions, seed 552. No assumption of 1,000 independent linguistic authors. These related checkpoints, fixed styles and consecutive operand draws limit extrapolation. Timing is workstation-specific. Count identities and deterministic gates have no useful stochastic confidence interval.

## Generation and admission

[Detailed diversity](b2-diversity.json). After the 16-call pilot, 100 intentions each received a single and four-slot request from both models. Style alternation in the final 20 confounded chat with multiplication and scenario with addition. Do not compare their causal effects. Each row below has 100 calls.

|Generator|Requested|Parsed|Admitted|Distinct within row|Seconds|
|---|---:|---:|---:|---:|---:|
|494M single|100|99|14|14|13.140|
|494M batch|400|400|74|55|16.160|
|7.6B single|100|90|2|2|46.277|
|7.6B batch|400|400|38|38|70.673|

Nominal generation throughput rose from 3.37 to 9.21 slots/s. Controlled distinct yield rose from 0.269 to 1.048/s. Removing the first paired group gave 16/54.87 s vs 91/86.06 s. Per-call token caps differed. More output budget and batching cannot be separated. Free probes parsed 16/16 and admitted 6/16 outside the primary. Batching improved this narrow yield, with diversity limited by repeated templates. No quality equivalence for unconstrained language.

Among 875 exact parsed strings only 99 distinct accepted strings survived, 98 after normalisation. These covered 45/100 intended tasks and 31 number-neutral wording patterns. At 20/40/60/80 groups the corresponding distinct counts were 23/40/65/82 and patterns 12/14/22/26. This is a poor substitute for balancing underrepresented families. Schedule missing operations and independent constructions before buying more paraphrases. Keep pair ancestry, spelling, changed operands and opposite meanings visible. High token overlap is a review signal only.

Strict admission checks both requested numerals, operation and an allowlist of syntactic frames. An independent arithmetic check reconstructed each accepted question using operand extraction and repeated addition. No reference disagreements. A separate analyst spot check shuffled 16 admissions and 16 parsed rejections without displaying admission status. All 16 admissions conveyed the intent. Eight rejections were viable semantic requests, six failed and two were disputed. Observed false admissions 0/16 audited admissions, semantically viable among rejections 8/16. These are stratified predictive fractions. The inspection was by the implementing assistant, with visible assigned goals and no independent human raters. A model-authored story may omit evidence and an accurate equation may give away the answer. Retain both as exploratory records. The conservative rule favoured literal phrasing and filtered hard inputs before any solver comparison.

[Spelled-number sensitivity](b2-followup.md) admitted exact number-name substitutions for checking only. Solvers received the original text. 26 matched intentions, 104 solver decisions including the original 24. Small solved 15/26 from each author, large 26/26 from each. Diagonal and cross cells both 41/52, paired difference 0 pp with a degenerate group interval. Simple lexical control 50/52. Same-checkpoint advantage remains unidentified outside this selected sample. No independent family, human, external or remote author evidence. No change to primary F11.

A later CLI smoke test on different operands admitted zero of 40 open-ended small-model slots despite parsing all. In a separate four-call constrained menu demonstration all 16 selections passed across eight patterns. These are authored regression alternatives. The small solver got only 8/16, followed by cache-only replay, reparsing and rescoring at the same outcome. Never count template choice as independent challenge construction.

## Reuse gates and scaling

The 27 deliberately incompatible keys all missed. Changed context and evidence, schema, tools, system, exact prompt, runtime, backend, quantisation, weight and tokenizer/template identities, decoding, draws and evaluator fields are tested. A reordered equivalent request hit. Changing two public records triggered exactly two new calls, giving affected-set precision and recall of 2/2. New solver on the same forty tasks required forty calls, solved 40/40 and took 14.03 s. Raw replay preserves the small solver's 20 errors perfectly. Reference correction invalidated only evaluation in synthetic tests. Concurrent connection denial, policy and partition rejection, corrupt payload and descendant quarantine, offline misses and explicit withdrawal were tested on disposable libraries. No deliberate destruction of research evidence. A failed timing window, process kill mid-call or machine power loss can still waste work. F04 uses a controlled exception after commit. Interrupted stats in the JSON are cumulative, including 40 prior calls.

[Scaling](b2-scale.json). Verified 10,200 deterministic rows, 17 families, 300 worlds with paired conditions. Compute 0.100 s, SQLite build 0.975 s and verified replay 0.653 s. Plain JSONL generation 0.146 s and read 0.023 s. Database 12,279,808 bytes against 3,063,288 line bytes. Plain lines lack the same integrity, exposure and dependency checks. In a separate lightweight integer-key table, 10k, 100k and 1M rows used 0.25, 2.60 and 27.07 MB, with 1,000 sampled lookups taking 84, 89 and 96 ms. These are infrastructure probes. No million-example quality claim. Additional single-transaction replay took 0.016 s inside the transaction excluding final commit. Keep the original per-access wall for F01.

## Cost ledger and limits

Windows 11, Intel Core Ultra 9 275HX, 33.7 GB RAM, RTX 5080 Laptop, driver 616.87. Private Ollama 0.40.15, pinned Q4_K_M Qwen2.5 Coder 494M and 7.6B, GPU requested 99 layers, eight threads, positive model VRAM and digest enforced. [Identity and weight sizes](l4d-pilot.json) are shared, excluded from F05. No model download. No separate shared reference blob in the primary language slot measurements. Intention and operands are inline. Later CLI collections also attach shared arithmetic references.

* Material generation including probes used 416 calls, 39,160 prompt and 17,572 generated tokens, 147.98 inference seconds, 157.55 process-tree CPU seconds, 6,614 gross package J and 14,588 GPU J. Device utilisation averaged 60% across meter samples. Primary 400 calls cost 146.25 s or 1.49 generation seconds per pooled distinct admission. About 66.7 package J and 147.6 GPU J per distinct admission, inclusive of rejected attempts. Grammar validation alone took 4.79 ms total. Storage, server startup and human review are outside these inference windows.
* Cross-check classification used 104 calls, regression economics 166. [Record](b2-results.json) separates model-specific tokens, clocks, memory, utilisation and energy. The main ledger covers 686 calls. Pilot 16, failed-yield CLI demonstration ten, menu four and menu scoring sixteen are separate engineering work. Code development, research planning, remote tokens, account consumption, human labour, GPU kernel time, whole-machine energy and idle lifetime maintenance are unavailable. No acquisition or operational AMI learning took place.
* Use separate ledger columns for phase, attempted and completed calls, tokens, cache accesses, rejected outputs, process CPU, wall, gross package J, whole GPU J, sample validity, storage change and verified unique count. The CLI worker counters cover live completed requests only. Do not treat missing counters as zero. Keep failures and open retries in the ledger. Physical counters include background work and sampling effects. No inference energy attribution to cached requests, no device summation.
* For the measured 40-request operation, fresh then r replays cost approximately 12.268 + 1.578r seconds. Repeating the entire service costs 12.268(1+r) under unchanged conditions. Reuse wins on the first repeat against that measured path. Initial implementation, ongoing curation and storage opportunity costs were not timed. The cheap deterministic control never breaks even on measured replay wall alone.

## Decision and release

Proceed to **M6 + R5** with immutable source groups, separate adjudication, exact raw-response keys and new observation budgets. Require fresh evidence for learning claims. No cache hit counts as acquired knowledge. Preserve cheap independent references and retain rejected cases. Hold new external and human ingestion for separate permission and split review. Avoid relying on the small reader for eligibility or on one local family for independent evaluation.

Codex 2026-12-30. [Registered rights](b2-census.md) and [actual protocol](b2-protocol.md) apply to the pilot, B2/1, follow-up and CLI smoke. Original synthetic content and sealed L4D fixtures for overlap only. Existing locally approved Qwen assets under [E4.2 terms](e42-hardware.md). Keep raw generated material and model metadata private in the library. Evaluation and local replay only. No weight redistribution, external publication, training, distillation, teaching or lesson transfer. AMI software MPL 2.0, writing CC BY 4.0, original measurements and O1 procedural plates CC0. Other rights remain with their owners. Recheck on new purpose, model, audience, withdrawal or retention condition.

Verification included cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (127), cargo build --release, list, converted plan/run and both mismatch examples. Release bench 100,000 iterations gave inline/reused/planned medians 262.96/297.90/325.22 ns per pair, preconstructed 13.74/78.99/97.15. M4 Python 185, perception 10, legacy 22. Ruff formatting and F checks on B2. Historical language reviews, galleries and audits through L4D, integration, school, composition, invariant, variation, knowledge, analogy, development, environment, O1, memory and E4.2 regression checks passed. Historical benchmark sampling and training were not rerun. The private B2 audit compared stored arrays and outcomes against aggregate results. The studio matched regenerated O1 bytes and read back flower counts 2, 2, 1. Cargo package listing checked for private artefacts.
