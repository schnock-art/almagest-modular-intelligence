# E4.2 | When does delegation help?

**Proceed to L1, keeping L2 separate.** The clearest win was reading a constrained display and delegating interval comparisons. General scene translation usually failed before execution. Exact arithmetic improved answers on a small exploratory set, at higher time per correct answer for the strongest model. No adaptive routing, model promotion or change to production contracts follows.

[Protocol](e42-protocol.md) | [Hardware and development](e42-hardware.md) | [Model digests](e42-models.json) | [Aggregates](e42-results.json) | [Original design](e42-design.md)

## What survived the gates?

On this workstation, 1,236 scheduled requests completed in six sessions. No HTTP errors. Twenty output limits counted as failures, including 13 small Qwen direct math answers. The first attempt stopped on a control index before scoring. Amendment bfa3749 preserved the partial data and restarted the same sample as run 2. Earlier exposure may affect file caches and temperature. No results were used for tuning.

Paired differences below are percentage points. Ratios compare summed candidate and reference times. Brackets give central 98.75% bootstrap intervals from 20,000 draws, conditional on this session order. CLEVR uses 52 question families across 64 independent images, vision resamples complete display pairs within one layout. The bounds address sampling variation, excluding machine, training, prompt and session variation.

| Candidate relative to reference | Correctness | Coverage | Time ratio | Gate |
| --- | --- | --- | --- | --- |
| H1 GPU / CPU Gemma OCR, 6 | 0 [0,0] | 0 [0,0] | .039 [.031,.044] | Pass on these pairs |
| H2 fresh M4+A2 / Gemma joint, 24 | +41.7 [16.7,66.7] | -16.7 [-37.5,0] | .017 [.017,.0174] | Coverage fails |
| H3 7B typed / same direct | -54.7 [-70.3,-38.3] | -87.5 [-96.7,-76.6] | 2.57 [2.36,2.80] | Fails |
| H4 0.5B typed / 7B direct | -57.8 [-71.9,-43.5] | -93.8 [-100,-85.2] | 1.23 [1.13,1.34] | Fails |

All six CPU and GPU readings matched word for word, about 25.7 times faster on GPU. H1 uses complete six-token returns for coverage. Zero observed discrepancies still permits a one-sided 95% upper disagreement rate of 39.3% under independent Bernoulli sampling (51.8% at 98.75%). Exact agreement in six cases cannot establish population parity. The design is sensitive to large differences. Other results are descriptive.

## Vision

Each cell gives exact transcription / issued decisions / correct decisions out of 24. Whitespace is normalized for transcription. A1 requires separate lines. Correct refusals count toward task success, abstentions stay outside issued coverage. Unknown is a valid interval result. Times are warm ordinary mean and p95 milliseconds, with bridge replay charged.

| Route | Ordinary | Challenge | Mean / p95 | Ordinary ms per correct |
| --- | --- | --- | --- | ---: |
| M4 + fresh A2 | 14 / 20 / 18 | 10 / 8 / 12 | 9.50 / 9.84 | 12.7 |
| M4 + fixed handwritten | 14 / 20 / 18 | 10 / 8 / 12 | 9.74 / 10.72 | 13.0 |
| M4 + rebuilt template | 14 / 20 / 18 | 10 / 8 / 12 | 9.89 / 10.88 | 13.2 |
| Gemma joint | 24 / 24 / 8 | 18 / 24 / 7 | 554 / 572 | 1,662 |
| Gemma OCR + A1 | 24 / 24 / 24 | 20 / 20 / 22 | 532 / 560 | 532 |
| Xiaomi OCR + A1 | 24 / 17 / 17 | 20 / 14 / 20 | 160 / 172 | 226 |

Gemma answered true on all 24 ordinary joint questions. The labels were eight true, fourteen false and two unknown. A constant false baseline would score 14. A separate extraction prompt plus A1 recovered both boundary cases. Both prompts transcribed every ordinary pair, so the joint mistakes can be localized beyond perception here. Prompt effects remain confounded on harder images. Xiaomi preserved the digits but lost row structure seven times. An adapter change would require fresh testing.

M4 identified both labels on all ordinary images, got 18 first rows and 14 numeric pairs and differences correct. Character error was 4.9% ordinary and 15.6% challenge. Panel 19 read 23.7 as 235.7 with confidence 72. The protected computation correctly executed a wrong observation. Even a high confidence floor cannot certify the evidence. Ordinary Gemma and Xiaomi character error was zero, challenge OCR about 1.4% each. Six challenges required refusal by design. Gemma joint issued six answers, Gemma OCR+A1 two, Xiaomi zero and fresh M4 one. Deliberate occlusion is a normative refusal rule even if a digit can be guessed. No route demonstrated general instrument safety.

All routes received identical pixels. M4 has fixed half-row segmentation, Tesseract confidence and provenance. The study A1 worker assumes ordering from returned lines and bounds values to two integer and one or two fractional digits. It cannot independently check pixel location or authenticate the source. A2 accepts broader numbers. The audit initially applied the narrow range to M4 and was corrected after panel 19. Synthetic variants have only two examples each, correlated with values. No inference to physical cameras, free-form documents or independent display templates.

## Language and capacity

Correct / issued on 64 questions. Direct includes the full serialized scene. Typed and postfix receive the question and schema, with local scene access during execution. The smaller grammar cannot express all targets, including comparisons of queried attributes. Postfix supports more operations. This design measures the combined interface and model.

| GPU model | Direct | Typed | Postfix | Mean ms respectively | Generated tokens respectively |
| --- | --- | --- | --- | --- | --- |
| Qwen 0.5B | 20 / 57 | 2 / 3 | 3 / 20 | 48 / 106 / 93 | 137 / 1206 / 1193 |
| Gemma 4B | 32 / 64 | 2 / 7 | 1 / 10 | 110 / 259 / 256 | 134 / 1111 / 1172 |
| Qwen 7B | 39 / 63 | 4 / 7 | 0 / 0 | 86 / 221 / 258 | 130 / 1268 / 1504 |

A3's positive existential grammar supported zero here. This is the existing narrow deterministic control. All 64 supplied programs and eight follow-ups reproduced labels under independent execution. No model received these programs. Seven issued typed answers from 7B yielded four correct. Fifty predicates were rejected (including noncanonical words), four operations were incompatible, one reference failed uniqueness and two requests explicitly declined. All 64 were syntactically structured. In scene48 a permitted spatial predicate yielded no instead of yes. The 0.5B postfix answer in scene6 made a Boolean comparison where a count was required. Static stack typing alone cannot verify intended answer type. Of three correct small postfix answers, two failed a changed-scene test (scene18 and scene20). Gemma's one correct postfix answer also failed. All four correct 7B typed answers survived available probes. Reversing axes or recoloring one object can falsify equivalence, never prove it.

On the same first 16 questions, 7B typed scored one with question alone, one with attributes, one with full scene and one without schema constraints. Free generation had nine syntax or shape failures. Gemma typed scored 0/1/1/0 across those variants and small Qwen zero throughout. Sixteen simple controls were easier for Gemma typed (10 correct), including two of five required refusals. Second questions on eight scenes gave 3, 3 and 5 direct successes for Gemma, large and small Qwen. No conversation state carried over. CPU Gemma and small Qwen each managed two direct answers and no correct translations on their first eight. Direct CPU means were 1.76 s and 388 ms. Capacity alone does not explain these results.

## Arithmetic as a separate hypothesis

On 16 fresh GSM8K normalized test groups, direct number to exact expression scores were 0 to 3 for small Qwen, 1 to 8 for Gemma and 4 to 13 for 7B. Independent AST arithmetic confirmed all 46 executed expressions. Three of 16 large-model expressions ran exactly but returned wrong results. Ten questions improved and one regressed for 7B. The strict number-only format, extra working tokens available through expressions and possible pretraining overlap limit interpretation. A direct wrong number alone cannot identify an arithmetic mistake. This uses an experimental exact rational evaluator, with B1 as independent check. No general solver or unit understanding is implied.

7B took 78 versus 286 ms per attempt and 313 versus 353 ms per correct result. A gain in correctness can matter even when unit cost rises. Replicate independently with equal scratch space, a compact arithmetic grammar, a calculator control and explicit unsupported units before committing to a translator.

## Physical accounting and reuse

Energy columns are separate gross joules per correct answer from Windows PDH package and NVML cumulative device counters. They include failed attempts. No summing or background subtraction. Coverage differs materially.

| Window | Package J | GPU J | Throughput per second |
| --- | ---: | ---: | ---: |
| M4 fresh, all 48 incl. challenges | 0.65 | 0.29 | 98.4 |
| CPU Gemma OCR, six | 868 | 241 | 0.074 |
| GPU Gemma OCR, ordinary | 18.75 | 58.91 | 1.88 |
| GPU Qwen 7B direct, scenes | 4.96 | 9.42 | 11.62 |
| GPU Qwen 7B typed, scenes | 125.00 | 355.73 | 4.52 |
| GPU Qwen small typed, scenes | 126.41 | 149.49 | 9.43 |

CPU-only rows include unrelated GPU activity. Native fresh aggregated 19.56 J package and 8.75 J device over 488 ms. Its window includes the worker. Model sums cover HTTP inference, excluding off-line bridge and prompt construction energy. Timing adds those measured stages. Inputs begin with prepared pixels or text. PNG conversion, preparation of the benchmark corpus, checkpoints, server process startup, shutdown and sampling setup are outside the comparison. M4 reuses a resident engine. No startup-adjusted native break-even claim.

At ~50 ms sampling, 691 of 1,335 adjacent 7B device counter differences were zero. Even 34 of 64 small direct requests had zero device delta. These are resolution effects. Short windows, noncontiguous sums, background workloads, thermal and power limits preclude fine energy ranking. Gross GPU means include idle consumption and may miss delayed updates. Whole-machine energy, allocator counts, independent tokenisation, queue, vision encoder and transport clocks are unavailable. Summed process user and system CPU deltas and resident high-water marks include the Python driver and server tree, with possible double counting of shared pages. They omit separately launched unrelated processes. Peak sums are conservative, not simultaneous allocations. Detailed windows, RAM, VRAM, request bytes, power and token rates are in the aggregates. Labels g, q, s and x mean Gemma, large Qwen, small Qwen and Xiaomi. First16 rows overlap the principal sample.

Gemma OCR median first token fell from 11.93 s CPU to 436 ms GPU. GPU prompt processing took 373 ms including visual work, generation 95 ms. For 7B direct versus typed, median prompt processing fell from 43 to 17 ms while decode rose from 11 to 172 ms. Runtime reported 173 versus 115 generated tokens/s. Cached prompt throughput cannot be interpreted as uncached throughput. Mean request sizes were 868 and 1,460 bytes. Median assembly took 35 and 15 microseconds. P95 wall rose from 117 to 295 ms. Seven successful typed replays took about 1.9, 2.3 and 2.0 microseconds for JSON, compilation and execution respectively in a separate tight loop. Full bridge median was 21 microseconds. Wall minus backend time mixes scheduling, serialization and IPC. The incremental cost is concentrated in output generation. GPU direct 7B used 6.20 process CPU seconds over 64 versus 15.16 typed, peak summed working sets around 2.8 GB. Gemma OCR GPU reached 11.0 GB host and 2.88 GB model VRAM.

First synthetic warm-up including load took 3.25 s for GPU Gemma, 3.77 s for large Qwen, 1.75 s for small Qwen and 3.09 s for Xiaomi. CPU Gemma took 21.47 s. Three seconds of GPU Gemma residency consumed 59.3 package and 84.3 device joules. For an illustrative session with one warm-up and N ordinary OCR tasks, mean seconds per task are approximately 0.532 + 3.25/N. At ten tasks, 0.857 s. Gross package joules per task are approximately 18.75 + (122.1 + 19.8 times idle seconds)/N. GPU joules are 58.91 + (134.1 + 28.1 times idle seconds)/N. These extrapolations assume stationary costs. Warm-up already performs work and post-load idle includes transients. They cannot determine an eviction threshold.

Adjacent identical translations were stable on all three models. Second requests still took 191, 138 and 78 ms for Gemma, 7B and small Qwen. No proof of specific KV reuse. A study-local exact key including model digest, typed arm, question and full scene took about 26 microseconds to hash and look up. Changed evidence and paraphrase both missed. For two models a checked cube-count procedure rebound correctly on two other scenes in about 3 microseconds, declining the paraphrase. This exploratory control uses a known template, charges no discovery and cannot justify caching unverified answers. A2 reuse in this campaign rebuilds its template each time. No compatible cross-model M5 representation established.

## Recommendation and reproduction

Keep direct deterministic execution for supported typed input. Use supervised extraction plus verified computation as a research baseline where high coverage justifies latency. Keep a direct 7B control and a small CPU control. No tested size qualified as a general scene translator. L1 should isolate semantic contracts, explicit scope, typed comparators, uniqueness, relations, uncertainty and refusal. L2 can then test smaller translators trained on independent question/program pairs with hard negatives and counterfactual scenes. Hold out entire templates and compositions, vary object order, equalize scene access and include direct scratch work. Keep L3 grounding and M5 state transfer separate.

Use the [B1 cache](benchmarks.md), M4 environment, matching [hardware and models](e42-hardware.md) and release workers. From the repository root in PowerShell run the following. The run command resumes completed checkpoints or starts local inference when absent. Use a new number after changes. The pilot is development only.

```powershell
cargo build --release
target/release/ami e42 hardware
target/release/ami e42 models
target/release/ami e42 verify
target/release/ami e42 run 2
target/release/ami e42 review 2
target/m4-env/Scripts/python.exe experiments/e42_audit.py 2
target/release/ami e42 compare 2
target/release/ami e42 trace 2 --case scene48
target/m4-env/Scripts/python.exe experiments/replay_e42.py 2
```

Review repeats local decoding, so microtimings change. The committed aggregate rounds to six decimals. The audit independently checks six logs and all placements, 72 reference programs, 152 generated scene computations, 46 arithmetic evaluations, 102 A1 decisions and 144 protected outcomes. It shares case selection, parsing and record loading with the study. Independent algorithm checks are not independent replication or external peer review. All data remains local under target/experiments/e42/2. Treat every consulted image and normalized question group as retired.
