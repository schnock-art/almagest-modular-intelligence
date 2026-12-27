# L2.1 | What transferred beyond two question families?

**Prioritize semantic scope and missing evidence before spending more on model size.** The frozen translator retained substantial single-link accuracy on synthetic paraphrases. It recovered just 45 of 2,048 broad external programs. Extending the representation to chains made depth tractable on controlled examples. Neither chaining nor a larger feature space resolved joins, comparisons and scope. None of four registered gates passed. Keep ask deterministic and keep all learned and routing arms offline.

[Registration and amendment](l21-protocol.md) · [Frozen identities](l21-original.json) · [Measurements and family counts](l21-results.json) · [Commands and sealed contributions](l21.md)

## What was independent?

Start 3dc6ac4 contains f29db6d. Historical L2 saved the original recipe and predictions but no optional-model weights. Before opening fresh data we reconstructed the three 8,080-coefficient models on the original 2,400 phrases, matched all 192 archived predictions and all 64 deterministic outputs, then pinned new arrays. This proves prediction replication on those examples only. Fresh evaluation reused those weights unchanged. Closed-slot seed 17 used its original checkpoint. No training on CLEVR, saved semantic memory, past answers or model-generated paraphrases.

The offline [B1](benchmarks.md) sample retires 2,048 further CLEVR validation images, one randomly hash-ranked question per image. It spans 89 official question families, 36 coarser terminal-operation by dependency categories (joins, same-attribute, relation, base), 1,553 operation/edge sequences ignoring literal parameters and 2,044 distinct questions. Removing common attribute words leaves 2,011 surface strings. Those are not 2,011 independent linguistic constructions. CLEVR uses external benchmark templates, which may recur across studies. It supplies independent construction, not free-form human language. A human-authored forecast panel remains unavailable.

The controlled sample uses 512 synthetic scenes, 256 ordered landmark triples, paired count/existence goals, 16 wording pairs and three depths per scene. There are 1,536 requests and 1,525 unique strings. The 1,024 nested questions use untrained multi-link structures. Another 128 scenes supply 128 ambiguity cases and 128 unsupported alterations. Total 3,840 requests on 2,688 scenes. The two controlled operations and 32 phrasings are author-designed tests. The 12 held forms per operation were separate from model fitting and share language with the training domain. No claim of 100 independently authored constructions. Our evidence is strongest for performance on the sampled populations.

The first run stopped on an unavailable material attribute. Before score inspection we registered refusal for missing query or filter evidence and restarted. Compressed panels match after the identity headers. Run 2 is the sole analysis. Historical results, weights and partial records remain local. The compiler validates a typed sequence of zero to three directed links, attribute conjunctions, unique references and a count, existence or attribute goal. Deterministic segmentation supplies direction and splits phrases for the models. Neither learned size nor fitting examples include the cost of designing that grammar. Supplied B1 graphs remain evaluator-only. Scoring requires a correct executed answer and matching program after commuting adjacent filters. A different but equivalent program can lose credit. Counterfactual falsification supplies a second check. The separate audit re-predicted five arms without labels, enumerated reference computations and verified their issued, correct and semantic totals.

## Registered gates and forecast ledger

Intervals are paired 98.75% percentile bounds, 20,000 draws, resampling wording or source families and three training seeds. Synthetic resampling retains complete depth triples and paired goals. H4 pools the external compatible group and generated sample. A small number of repeated forms limits inference. Intervals do not capture researcher choices, domain change or hardware variation.

| Measurement | Observed | Uncertainty and decision |
| --- | --- | --- |
| H1 frozen 8K, held single-link phrasing | 317/384 each seed, 82.55% | 54.69–100%, lower bound below 75% |
| Historical deterministic, familiar forms | 128/128 | 100–100% within four forms, no population guarantee |
| H2 selected 51K vs stronger parser, held single | 110/384 vs 304/384, -50.52 points | -79.17 to -17.19 points, fails +5 |
| H3 training diversity vs fourfold feature increase | +13.72 vs +2.43 points, difference +11.28 | -9.20 to +31.60 points, fails +5 |
| H4 selected sub-million model, expanded compatible | 720/2,076 each seed, 34.68% | 17.94–52.95%, fails 70% |
| H4 warm CPU prediction | 0.197 ms median, 0.233 ms p95 | 1,024 timed inputs, clears both speed limits |
| Held three-link vs one-link, selected | 110/384 vs 110/384, zero difference | Same correctness indicator for every pair, three-link 8.33–52.08% |
| Held three-link vs one-link, frozen | 0/384 vs 317/384 | -82.55 points, original structure cannot express nesting |
| Unseen external broad, selected | 198/2,048, 9.67% | 4.46–16.05% |
| Challenging generated answer hits falsified, selected | 91/765, 11.90% | Descriptive 95% form bootstrap 2.90–23.93% |
| Intended reference retained, first vs first four | 28/128 vs 107/128 | +61.72 points, descriptive 95% interval +53.13 to +70.31 |
| Fallback vs strongest standalone on compatible mix | 1,705/2,076 vs 1,601/2,076 | +5.01 points, descriptive paired 98.75% interval +0.10 to +14.21 |

The forecast ledger is independent. For genuinely unaided human paraphrase performance no estimate is available. The development-selected model is the diverse 2,048-bin arm. It was chosen using phrase accuracy before inspecting test outcomes. The best observed learned single-link result here belongs to the frozen model. It would be misleading to select that result retrospectively as the preregistered winner. On held single links fallback got 336/384 against 317 frozen and 304 expanded rules.

## What limited performance?

| Arm | Broad faithful /2,048 | All controlled faithful /1,536 | Compatible faithful / correct answers / issued out of 2,076 | Unsupported proposals /128 |
| --- | ---: | ---: | --- | ---: |
| Closed historical slots | 0 | 0 | 0 / 207 / 569 | 128 |
| Original L2 rules | 45 | 144 | 189 / 189 / 193 | 0 |
| Frozen 8K | 45 | 445 | 490 / 501 / 628 | 128 |
| Expanded deterministic | 305 | 1,296 | 1,601 / 1,601 / 1,601 | 28 |
| Selected heads | 198 | 522 | 720 / 994 / 1,433 | 28 |
| Rules then learned fallback | 313 | 1,392 | 1,705 / 1,707 / 1,826 | 28 |
| Confidence gate | 293 | 1,176 | 1,469 / 1,490 / 1,570 | 28 |
| Independent agreement | 190 | 426 | 616 / 616 / 616 | 12 |
| Binding agreement then goal resolution | 198 | 534 | 732 / 732 / 736 | 16 |

Only 540/2,048 external reference graphs fit the linear compiler. The rest include 199 integer comparisons, 373 attribute comparisons and graphs containing 183 unions and 119 intersections, with possible overlap across categories. A supplied reference interpreter executed all 2,048. The 1,508 outside-chain graphs account for 81.5% of the selected model's 1,850 semantic failures. More training alone cannot produce their canonical structures through this port. Semantic shortcuts may still agree on individual worlds. Of the remaining failures, 169 references were unresolved, 136 had a different goal and 37 had attribute or binding mismatches. These are first observed discrepancies. Vocabulary, reference, polarity, quantifier scope and attachment causes can overlap. No execution discrepancy survived replay.

Nested results require care. A template contributes the same target phrase at each depth. Appending a uniquely colored anchor leaves the target and intended answer unchanged, extending a completely specified reference. Direction words and argument order are resolved by code. Identical correctness on these pairs does not establish learned recursion. Selected heads got both members of 46/256 count/existence pairs right at each depth, versus 208/256 for fallback. On external input the selected model got 100/1,040 zero-relation, 49/424 one-relation, 26/454 two-relation and 23/130 three-relation requests. At up to 15 words, 138/814 shallow examples succeeded but only two deep examples existed. Among longer questions 11/650 shallow and 49/582 deep succeeded. Length and depth cannot be causally separated here. Per-feature histograms are in the aggregate.

On generated inputs, of 765 apparently correct selected answers, 243 had structural discrepancies. At least one modified world remained defined for 208. Ninety-one were contradicted. Across both populations 93/994 selected hits and 26/599 frozen hits were contradicted. Surviving changes do not establish equivalence. Case 2057 shows a correct negative existential answer with an incorrect attribute binding. The unsupported column measures proposed interpretations before resolution. Agreement reduces proposals but still misses unsupported scope. The fallback added 104 faithful outcomes and 119 wrong issued answers relative to expanded rules. Coverage-only routing would hide that trade-off.

## Capacity, education and acquisition

Classification uses five field heads over unsigned character word-boundary 2?4 grams. We measured 12,825 and 51,225 learned coefficients including intercepts, with 512 and 2,048 hash bins respectively. No learned tokenizer, embeddings, projection or decoder. The frozen baseline adds a TF-IDF vocabulary and IDF statistics outside its 8,080 coefficient count. We did not scale further after the 204,825-coefficient pilot tied the diverse 51K at 480/480 on development phrases. Training diversity includes synonyms and framing changes, so lexical and syntactic contributions are not independently identified.

| Held wording, all depths | Seed 17 | Seed 43 | Seed 79 |
| --- | ---: | ---: | ---: |
| Repeated 512 | 144 | 144 | 144 |
| Repeated 2048 | 192 | 192 | 192 |
| Diverse 512 | 318 | 330 | 318 |
| Diverse 2048 | 330 | 330 | 330 |

Each denominator is 1,152, with matched factors across 2,400 training examples. Unique training strings increased from 787 to 2,166. Main effect intervals were -8.33 to +36.46 points for diversity and 0 to +7.90 for capacity. Despite 480/480 development, 822/1,152 held semantic errors remained in the larger diverse arm. Held three-link errors were 274/384. Repetition reached a mean 0.219 s per build, diverse 0.234 s. This is example-matched, with no exact compute-matched training comparison.

At 1,200 selected training items the random arm achieved 719/718/723 compatible hits and the error-first, uncertainty-tiebreak arm 724/741/729. The latter took 0.223 s versus 0.134 s on average, including a preliminary model and selection. It assumes labels for the entire pool. This is a selection diagnostic with A4.1-style disagreement, not a demonstrated saving in annotation cost. Neither the active arm nor doubling random exposure establishes a robust improvement.

## Reference ambiguity

The candidates are possible bindings in scene order, not ranked posterior interpretations. The hidden intended index was uniformly drawn. No linguistic cues favor early indices. Alternative ordering spreads candidates over x positions, which favors finding extremes in this particular left-count task.

| Policy | Intended retained | Current answers | Wrong answers | Clarifications | Resolvable from retained IDs |
| --- | ---: | ---: | ---: | ---: | ---: |
| First | 28 | 128 | 45 | 0 | 0 |
| First two | 65 | 69 | 11 | 59 | 35 |
| First four | 107 | 43 | 1 | 85 | 68 |
| Spread, up to four | 106 | 39 | 0 | 89 | 73 |
| Complete | 128 | 39 | 0 | 89 | 89 |

All candidates agreed for 39 current goals. Reuse could still depend on the actual sphere. Keep the binding unresolved. With a full index list the post-hoc structured clarification probe resolved 128/128 ideal replies and rejected 512 missing, ambiguous, unsupported or stale replies. That is a simulated cooperative respondent. No claim about actual conversation. Candidate selection and agreement over all 128 took about 82, 37, 43, 160 and 42 microseconds respectively in a single replay of precomputed outcomes. These very short timings exclude binding generation and human response.

## Economics

Same [Windows laptop](e42-hardware.md), balanced workstation setting inherited, CPU training and inference. No model GPU use. The 18 builds including generated examples, selection, dev scoring and checkpoints took 4.22 s elapsed, 3.67 worker CPU seconds and 117.28 gross package J. Background GPU energy 57.85 J. Worker startup 1.33 s separately. Peak worker RAM 125 MB training and 167 MB evaluation including panels and imported libraries. Selected compressed numeric checkpoint 68,185 bytes, original seed 17 snapshot 27,661 bytes. Shared isolated Python environment about 201 MB excluding base interpreter, OS, AMI and cached data. Model loading in an initialized process took 2.09 ms selected and 1.52 ms frozen. Complete standalone deployment size and isolated component energy unavailable.

Warm timing uses 512 external and 512 synthetic singles, including failed translations. Median, p95 and p99 in microseconds, prediction then full evaluation through validation and execution. No fixture loading, response formatting, CLI launch or ground truth replay inside these clocks. Throughput and energy use separate post-hoc two-second repeat windows on the same inputs, including scorer overhead.

| Route | Prediction | Total | Requests/s | Package mJ per faithful / correct answer |
| --- | --- | --- | ---: | --- |
| Expanded rules | 7 / 12 / 16 | 26 / 41 / 67 | 49,364 | 1.27 / 1.27 |
| Frozen | 278 / 316 / 341 | 309 / 356 / 379 | 4,895 | 12.85 / 11.74 |
| Selected | 197 / 233 / 252 | 221 / 282 / 315 | 6,788 | 24.21 / 17.47 |
| Fallback | 8 / 248 / 286 | 31 / 284 / 349 | 20,515 | 2.50 / 2.50 |

The registered short windows returned zero device deltas for some routes. Repeated gross package totals were 63.57, 58.72, 77.28 and 56.54 J. GPU background totals were 28.06, 28.42, 28.65 and 27.08 J separately. Never sum these into wall energy. No randomized multi-machine replication or energy superiority claim. Charging a 0.233 s build against the approximately 156 microsecond throughput advantage of fallback over selected heads alone gives roughly 1,500 requests to save that time. Both use the same trained model, so this is illustrative only. Against the stronger rules-only baseline, fallback costs more per request and has no time-only break-even. Training economics depend on the value of extra correct results and the cost of wrong acceptance. E4.2 GPU results concern different questions and privileges. There was no new matched general-purpose model campaign.

## Recommendation

Proceed only to a bounded L3 grounding diagnostic with explicit frame, missing-evidence and clarification controls. In parallel, extend L1 goal composition for joins, comparisons and quantifier scope before another capacity sweep. Require an unseen contributed panel and unsafe-acceptance gate before considering learned routing. Keep existing nonlinguistic paths. No evidence here warrants memory promotion, teacher expansion or latent exchange.
