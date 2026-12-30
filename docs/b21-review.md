# B2.1 | Completed campaign review

[Protocol](b21-protocol.md) and [operator guide](b21.md). The private campaign reached its ceiling of 100,000 requested slots in 26,708.3 active seconds (7 h 25 min). It recorded 40,000 completed calls across 10,000 intentions. Each intention has both model checkpoints and both batch sizes. The initial worker failures preceded a restart with repetition abort handling. The ledger retains three failures and two retries from that episode. All analysis used saved records.

## Evidence audit

Run experiments/audit_b21.py with the existing M4 Python and the original corpus directory as its argument. The audit opens the original database read only, checks SQLite integrity, verifies record keys, dependencies and response placement, checks call order and reconstructs the exact requests. It independently recalculates arithmetic and spatial reference answers, then replays the original decision rules. It reproduced every saved decision, aggregate and reserved audit sample. All 40,000 distinct response handles were accounted for. This verifies persistence, calculation and reproducibility. The decision rule replay does not establish paraphrase fidelity.

The saved audit sample uses deterministic hash priority within admission strata. These strata must be hidden during adjudication. Cases selected into more than one stratum need deduplication and split specific weights. No independent semantic ratings exist in the persisted record. A subsequent authorised reviewer needs private local access, the wording, typed reference and relevant context, with model and rule verdict hidden. Use equivalent, meaning changed, ambiguous and unusable labels. Reconcile disagreements and estimate weighted rates clustered by source pair. Do not publish sample identifiers or text.

## Forecasts

Rates below describe this completed, fixed corpus. They are census quantities. Generalisation intervals would require independent semantic labels and a defensible sampling population. The scheduled comparisons share related task pairs, templates and two checkpoints of one model family.

|Forecast|Result|Denominator or comparison|
|---|---|---|
|F01 Parseable slots|98.464%|98,464 / 100,000|
|F02 Improved arithmetic admission|23.13%|1,064 / 4,600|
|F03 Improvement over strict B2|+3.72 percentage points|1,064 versus 893 / 4,600|
|F04 Semantic viability among strict rejections|Unavailable|3,707 arithmetic slots failed the strict check. Viability requires independent labels.|
|F05 Incorrect admission|Unavailable|3,736 controlled admissions. The reserved sample has no independent labels.|
|F06 Normalised duplicate rate|17.38%|17,118 redundant slots / 98,464 parsed within intention and evidence|
|F07 Large minus small semantic fidelity|Unavailable|Controlled admission was 1,281 versus 2,455 of 50,000, a difference of -2.35 points. This is a rule coverage contrast.|
|F08 Batch versus single yield|+19.63%|1,608 / 14,755.98 s versus 561 / 6,158.77 s, distinct verified forms within each arm|
|F09 Directed versus fixed yield|-33.63%|77 / 10,067.75 s versus 125 / 10,847.01 s, distinct verified patterns within each arm|
|F10 Uncertain or unassessed|96.248%|86,789 provisional + 7,923 disputed + 1,536 unassessed, divided by 100,000|
|F11 Offline revalidation saving|99.95%|9.82 s verified replay versus 20,914.75 s original inference windows. Entire audit took 10.39 s. One replay timing.|
|F12 Late fixed patterns|8.8%|11 / 125 fixed patterns first seen after 75% of recorded fixed inference time|

There were 39,211 normal stops, 776 length stops and 13 repetition aborts. Sixteen parsed strings were rejected by the rule. Deduplication left 1,885 distinct controlled verifications, with 54,572 number and colour neutral patterns across all parsed wording. These patterns measure surface variation. They can count malformed intentions as novel or merge semantically different phrases. The semantic fingerprint preserves the typed intent for duplicate removal.

Arithmetic supplied 1,064 verifications from 4,600 slots and units 690 from 4,840. Spatial supplied zero from 9,420. Combined instructions supplied nine from 5,540. These differences track the narrow rule coverage, particularly exact frames outside arithmetic. A model can express the right meaning and fail the frame check. The larger checkpoint parsed more outputs (49,914 versus 48,550), produced more globally new surface patterns at its observed position in the schedule and received fewer controlled admissions. The population does not support a semantic ranking.

Batching made four slots available per call and used a different token cap. F08 measures the joint operating configurations on matched intentions. F09 measures complete realised allocation policies. Directed scheduling changed the family mix and downweighted families with accumulated verifiable forms, including arithmetic. The measured deficit supports keeping fixed allocation for this verification objective. It does not isolate a novelty mechanism or establish the outcome with a better verifier. The late pattern fraction and extra provisional volume argue against extending the same run to obtain more verified examples.

## Cost and decision

The corpus occupied about 327.5 MB at the final checkpoint. Completed request windows covered 3.20 million prompt tokens and 2.36 million output tokens with 13 missing observations in each token counter, 21,453.8 process tree CPU seconds, 613.8 kJ gross CPU package energy and 2,200.2 kJ gross GPU energy. Energy domains remain separate. Failed attempt energy and whole machine energy are unavailable. At the observed rate the run used about 11.1 measured inference seconds per distinct controlled verification, including unsuccessful slots.

Proceed to **M6 + R5** with fresh observations, independent scoring and versioned retention. Keep this corpus available for later revalidation and for designing development tasks. Prioritise independent adjudication of the reserved sample and richer meaning checks before making any training decision. Preserve all raw observations privately under the original B2.1 terms. The external collections are separate evidence and were not used. No reported counts imply new training, transfer or publication rights.
