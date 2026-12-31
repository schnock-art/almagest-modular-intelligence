# B2.2.1 and B3.1 operator campaign review

[Registration](b31-protocol.md) · [Examiner and rights](b31.md) · [Audit](../experiments/audit_exam31.py)

## Memory economics

Proceed to M6 + R5 with resident recomputation and bounded LRU as comparators. Stable expensive computation benefited from retention. Cheap work showed no reliable saving.

| Jobs | Stable | Cheap | Sparse changes | Dense changes |
|---:|---:|---:|---:|---:|
| 1 | −5.1% | −3.7% | −2.1% | −16.1% |
| 10 | 5.1% | −4.5% | 12.7% | 4.7% |
| 100 | 22.5% | −3.6% | 20.5% | 9.1% |
| 1,000 | 18.0% | −1.3% | 18.5% | 9.6% |
| 10,000 | 16.3% | −3.3% | 13.0% | 11.4% |

Each entry is one minus total resident LRU wall time divided by total resident recomputation time across eight paired blocks. All three arms passed the recorded numerical checksum in all 160 blocks. The checksum covers a lifetime aggregate, so individual errors could cancel. The last eight dense 10,000-job blocks used the documented revision rollover after resumption.

| Forecast, 1,000 stable jobs | Eight-block totals | Saving | Paired 95% interval |
|---|---|---:|---:|
| F11 resident retention | 54.64 ms LRU / 66.67 ms recomputation | 18.03% | 13.70–21.98% |
| F12 resident recomputation | 66.67 ms resident / 123.94 ms fresh process | 46.21% | 41.42–52.41% |

F12 compares warm service with fresh process execution including shutdown. It cannot isolate launch alone. Each RPC carries a whole lifetime. Resident windows exclude 46.24 ms total setup. Charging setup once to each competing policy in a separate single-batch deployment gives 100.89 versus 112.91 ms, a derived 10.65% retention saving. Resident recomputation then saves 8.90% against fresh launch. F11 and F12 have different denominators and cannot be added.

The examiner resamples eight paired blocks 1,000 times. At 10 jobs the stable interval spans −4.7% to 13.8%. At 100 it spans 8.1% to 32.8%, the first tested length entirely above the 5% materiality threshold. The precise crossover remains unknown. The 1,000-job cheap interval spans −59.8% to 35.0%. These workstation results are descriptive. No confirmatory significance or energy claim follows.

## Architectural examination

| Outcome | Standard | Comprehensive |
|---|---:|---:|
| Mixed-unit interval correct | 2,000/2,000 | 10,000/10,000 |
| Composition answers correct | 1,378/1,378 | 6,890/6,890 |
| Required composition refusals | 622/622 | 3,110/3,110 |
| Supplied scene goal correct | 2,000/2,000 | 10,000/10,000 |
| English verified | 1,500/2,000 | 7,500/10,000 |

Every shared outcome matched across the three nested profiles after removing timing. In Comprehensive, postposed colour and tally wording each contributed 1,250 failures. All six other forms succeeded. English issued 7,500 answers with zero incorrect commitments. Supplying the goal recovered every failure. The 25-point loss reflects the deliberate weighting of eight constructions. Repeated scenes cannot establish a population rate for natural English.

The historical CLEVR panel yielded zero commitments for the narrow A3 grammar and 72/72 correct executions with supplied B1 programs across 64 retired scenes. F07 lacks matched mathematical language, F08 lacks paired independent wording and F09–10 lack crossed end-to-end interventions.

## Semantic review

Keep automatic admission closed. Each full development run covered 14 strategies on the same 27 items. The earlier pilot overlaps these controls. The highest observed balanced accuracy per checkpoint is shown retrospectively. Valid acceptance and corruption detection have equal weight. Abstentions count as misses. One ambiguous control falls outside the two classes.

| Reviewer and strategy | Valid accepted | Corruptions detected | False admissions | Balanced accuracy |
|---|---:|---:|---:|---:|
| Gemma 3 4B frozen | 10/14 | 11/12 | 1/12 | 81.5% |
| Qwen Coder 0.5B few-shot | 13/14 | 2/12 | 10/12 | 54.8% |
| Larger Qwen Coder, plain | 11/14 | 12/12 | 0/12 | 89.3% |

Gemma's explicit three-way prompt accepted 13 valid items but falsely admitted five corruptions, reducing balanced accuracy to 71.4%. Same-seed repeats reproduced all 27 three-way decisions on each checkpoint. Reversing presentation changed 5, 1 and 3 decisions respectively in table order. Qwen shares family with the generators. Differences in training and prompting prevent a capacity-only interpretation.

The reserved Gemma audit has 314 slots including 64 without wording. Of 250 available expressions the frozen mapping accepted 3, classified 22 different and left 225 unresolved. The three-way and hybrid arms each accepted 221, classified 11 different and left 18 unresolved. All eight exact matches moved from unresolved to equivalent. The hybrid accepted 64/64 controlled verifications, 57/64 strict rejections, 53/64 provisional, 58/64 disputed and 7/16 rejected. Strata overlap. These are reviewer decisions with unknown correctness. Development false admissions make corpus viability indeterminate.

F01–06 remain open. No independent selection, calibration, protected evaluation or eligible representative ledger was present. Test the larger Qwen plain response on independently labelled minimal pairs and order reversals before corpus expansion.

## Reproduction

Run `& target/m4-env/Scripts/python.exe experiments/audit_exam31.py` from the checkout. Eleven completed SQLite ledgers passed integrity and count checks. The audit recounts judgments, checks benchmark summaries and overlapping outcomes, verifies recorded checksum flags and reproduces F11–12 with the registered interval routine. No inference or acquisition was repeated. Rights and exposure follow the operator guide. CLEVR v1.0 by Johnson et al., Facebook 2017, CC BY 4.0, contributed saved regression outcomes under the [existing notice](../THIRD_PARTY_NOTICES.md). Only aggregate analysis and code are included.
