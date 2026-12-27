# L2 | Compact translation and the cost of missing arguments

[Original registration](l2-protocol.md) · [Follow-up registration](l-open-protocol.md) · [L1](l1-review.md) · [Results and manifests](l-results.json)

**Retain the deterministic path and test wider binding before L3.** A small CPU classifier can reconstruct goals in a restricted grammar. A strong lexical comparator tied the best learned result. The broad language problem remains open.

## First experiment

We generated 648 demonstrations from a cross product of operations, colors, four directions and three shapes. Three phrasings trained each familiar tuple. A fourth served development. We withheld 24 complete color/direction/shape combinations across all three goals. Eight test forms included changes of order, synonyms, negation, extra information and changed quantifiers. Some forms reuse familiar language. The test isolates composition within a shared ontology. CLEVR supplies independent natural-language transfer, with template recurrence and only two matched families.

A CPU word-unigram/bigram encoder uses fixed unsigned hashing and logistic classifiers. A 256-bin pilot gave .921 development operation accuracy versus .958 at 2,048 bins. Other fields reached 1.0. Freeze 2,048, 24 epochs and seeds 17, 43, 79. The 36,882 coefficients and intercepts of the four heads predict goal, color, direction and reference shape independently. A 442,584 parameter alternative selects one complete training tuple. Fixed classifiers cannot invent classes. These are small discriminative models. No scale law or minimum model size follows.

| Arm | Exact /576 held combinations | Exact /48 external | Correct answers /48 | Issued /48 |
| --- | ---: | ---: | ---: | ---: |
| Original grammar | 144 | 18 | 18 | 18 |
| Attribute lexical rule | 576 | 0 | 6 | 6 |
| Four heads | 385, 388, 385 | 0 | 6, 6, 7 | 9, 11, 12 |
| Whole tuple | 0 each | 0 | 7 each | 11, 10, 12 |
| Filtered teacher + seed 17 | 382 | 0 | 7 | 10 |
| E4.2 Qwen 7B typed | unavailable | 1 | 2 | 3 |
| Same Qwen direct | unavailable | unavailable | 28 | 48 |

**H2 failed.** Paired mean exact difference against the stronger deterministic comparator was -33.0 points, 98.33% interval -60.7 to -9.2. The first two forms were perfect for seed 17, versus 15/72 on the third. All three changed goals were recovered together on 120–124 of 192 form/attribute groups. Whole tuple reached 100% development classification and zero held exact goals by construction. It still got 95–101 answers right in the first world. None survived all three. Independent enumeration checked 1,728 labeled worlds.

**H3 passed its answer-only rule narrowly and failed as evidence of faithful delegation.** The mean answer difference versus matched Qwen typed was +9.0 points, interval +5.26 to +13.79. The entire native vocabulary could express **zero of the 48** external goals exactly. It demanded a color-only target and a shape-only reference. Questions often needed size, material, unspecified shape or several attributes. The first transfer question used a pronoun and a gray reference. Seed 17 invented a cube. This is a design error in the first learned interface. Accidental successes are a warning against answer-only rewards. On the broad 128, heads returned 5–7 correct answers with 22–28 issued per seed, zero exact matches to lifted goals. Unliftable goals count against exact coverage.

**H4 failed.** Compared with direct Qwen, the interval for answer difference was -51.7 to -36.8 points. Issued coverage ranged from 13.8 to 31.6% in bootstrap draws at the registered bounds and correctness from 10.5 to 17.2%. Timing cleared the hurdle. Intervals resample whole families and seeds or synthetic forms and attribute tuples, with 20,000 draws. Two external families and three seeds cannot support reliable population inference. No external template novelty or independence across related questions assumed.

## Optional attribute follow-up

After identifying the schema failure, we registered a new sample. Each phrase has optional size, color, material and shape, with a shared character n-gram encoder. One head supplies the goal. Explicit direction splitting and a narrowly defined reference rule handle a fronted antecedent. No retraining on benchmark questions. This changes several factors together.

On **64 new single-relation questions**, original grammar scored 22/64. Expanded lexical parsing and all three 8,080-parameter classifiers each scored **64/64 exact and correct**. The five-point learned advantage failed, with paired interval [0,0]. This degenerate bound only describes the tie here. The audit re-executed reference programs under axis reversals and color interventions. All four methods agreed on 140 defined cases, including 56 changed answers. The other 52 lost a defined reference. This cannot establish general equivalence. The expanded lexical rule proposed an interpretation for one of twelve unsupported controls. It assumes an existential goal when count cues are absent. Keep it offline. No independent OOD safety claim for follow-up models.

The follow-up used 2,400 generated phrases. Per seed fitting took 114–120 ms and predicting all 64 took 18.6–19.4 ms excluding execution. The full process including imports and all seeds took 1.92 s, 54.69 J package and 26.47 J GPU background. Peak worker working set 124 MB. Preparation uses shared vectorization. This is not a matched latency comparison to the earlier 48.

## Ambiguity and calibration

Seed 17 proposed goals on all twelve unsupported probes. At minimum head softmax .80 two survived. On synthetic questions 306/362 selected were correct. On transfer, 13 passed the score threshold, five yielded answers and all five matched the label, despite zero faithful goals. A selection score cannot certify compatibility, perception, execution or evidence. The lexical comparator abstained on all twelve in the first study.

Of 48 learned proposals, 35 had multiple reference bindings. Thirteen agreed for the immediate goal and 22 needed clarification. Taking the first, first two or all scene-order alternatives left 32, 12 and zero conflicting binding outcomes among answered questions, with 0, 12 and 22 clarifications respectively. This diagnostic weights possible bindings equally and assumes the predicted goal. It measures disagreement risk, not truth. The small aggregation loops took 22, 14 and 11 microseconds overall excluding enumeration. No ranking or speed claim. Structured clarification keeps all hypotheses, even under present agreement. Future interactions may separate them. No inference about calibrated top-K ranking.

## Physical and lifetime economics

Same Windows workstation as [E4.2](e42-hardware.md). Local CPU-only scikit-learn training and inference, isolated Ollama 0.40.15 Qwen 7B GPU comparison, full 29/29 placement and 4,755 MB model VRAM. No external services. M4 Python 3.12.16 controlled the trials. Training Python 3.12.10 in a separate environment. Model weights, inputs, local outputs and scenes remain under target/experiments/language.

| Warm single request arm | Elapsed ms | Process CPU seconds over window | Gross package J | Gross GPU J |
| --- | ---: | ---: | ---: | ---: |
| Original rules, 960 | .0165 | .016 | .68 | unresolved |
| Native heads, 960 | .194 | .188 | 4.76 | 3.94 |
| Same heads through JSON, 960 | .202 | .203 | 6.33 | 4.03 |
| Whole tuple, 960 | 1.790 | 1.703 | 42.80 | 34.10 |
| Qwen direct, 48 | 89.3 | 4.16 | 140.40 | 257.48 |
| Qwen typed, 48 | 193.8 | 9.72 | 285.41 | 864.23 |

Twenty repeats per external input for CPU, no answer cache. CPU elapsed includes vectorization through formatted results, failures and exact equality checking. Qwen windows cover streamed generation including transport, excluding evaluator replay and local scoring. Conservative comparison for timing. Native throughput about 5,167 requests/s, direct Qwen 11.2/s. Direct versus typed generated 96 versus 867 tokens, median first token 74 versus 47 ms, decode 11 versus 144 ms. The 8 microsecond native versus JSON difference measures a conversion, not an autoregressive decoding advantage. One fixed-order window per arm with different coverage and many refusals. RAM peaks 113–118 MB for CPU inference workers. Aggregate CPU fields cpu and peak refer to worker measurements, cpu_s and peak_MB to controller for those rows.

Package energy per correct answer was about 0.040 J for native seed 17 including accidental hits, versus 5.01 J direct and 142.70 J typed. GPU energy per correct was about .033 J background, 9.20 J and 432 J respectively. Per faithful native success is undefined. Short windows are counter-resolution limited, especially rules at 17 ms. No whole-machine energy, stage-specific energy, allocator or reliable per-token power claim. The device counters are separate gross scopes.

Four combined training runs including startup and checkpoint writing consumed 2.38 s and 69.45 package J. Per fit about .19 s for both alternatives. Compressed combined checkpoints around 195 kB. First load including sklearn imports took 1.03 s. GPU test warm-up took 2.22 s. Against an already resident direct Qwen, charging all measured training plus first load would require roughly 39 requests to recover latency alone. The comparison fails matched quality, so **no defensible economic break-even**. The stronger synthetic lexical result argues against paying even this training cost for a closed grammar.

Only one of 24 teacher outputs exactly matched the independently generated semantic tuple. No unverified teacher text entered training. Inference took 4.00 s plus 3.96 s warm-up and 253.2 package J plus 464.1 device J combined. The filtered example reduced seed 17 stress exact hits by three. One accepted demonstration provides inadequate evidence for distillation. The local [Qwen licence](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/main/LICENSE) and dataset notices are documented in E4.2 and B1. Models trained only on procedural text. No model redistribution.

## Reproduction

Use a separate fresh workspace for a new replication, installed E4.2 model digest, pinned B1 caches, Windows counters and the L1 setup. The run number binds to the local L1 panel. Archived historical diagnosis additionally requires E4.2 raw records. Read the protocols before running.

```powershell
uv venv target/l2-env --python 3.12
uv pip install --python target/l2-env/Scripts/python.exe scikit-learn==1.7.2 numpy==2.3.5 scipy==1.18.1 psutil==7.1.3 joblib==1.6.0 threadpoolctl==3.8.0
target/release/ami l1 run 1
target/release/ami l2 pilot 1
target/release/ami l2 train 1
target/release/ami l2 evaluate 1
target/release/ami l2 compare 1
target/release/ami l2 trace 1 0
target/m4-env/Scripts/python.exe experiments/l_audit.py 1
target/m4-env/Scripts/python.exe experiments/l_open.py
target/m4-env/Scripts/python.exe experiments/l_verify.py
```

The audit uses a separate reference interpreter and binding enumeration, sharing source adapters. No external peer review. Follow-up open1 is fixed to the run 1 exclusions. Do not silently reuse these samples. Before grounding, preregister independent authored families, unsupported inputs, missing evidence, denser nested relations, alternative bindings and a strong rule comparator. Retain exact semantic and disagreement gates. Neither learned path is enabled by default.
