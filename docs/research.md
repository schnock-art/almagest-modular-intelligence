# Research roadmap and experiments

[Overview](../README.md) · [Architecture](architecture.md) · [First implementation](m1.md)

## Hypothesis

A system can acquire a useful capability by improving how existing modules communicate, even when their internal weights stay fixed. The evidence we want is better task performance or lower total cost at a declared quality level on unseen examples.

We will measure the contribution of an individual module, a composition of modules, a whole instance and eventually a cooperating group. Keep capacity and compute budgets visible when comparing scales. An improvement from adding a larger model alone cannot establish a benefit from interaction.

## Order of work

| Stage | Question | Evidence for the next decision |
| --- | --- | --- |
| M1 · Typed ports | Can the engine connect, convert and refuse predictably? | Passing [acceptance cases](m1.md), plans and CPU overhead measurements |
| M2 · Composition | Can a different producer or solver be substituted without editing its neighbours? | Two independent producers and interchangeable solvers agree within declared tolerances on held-out observations. A third task reuses a module unchanged. |
| M2.1 · Adaptive precision and cross-domain reuse | Does bounded escalation improve cost at matched decision quality, and can typed numerical capabilities cross domains? | Compare fixed, adaptive and analytic routes on the same full-domain inputs; test Cartesian orientation and field-of-view without conflating them with longitude. |
| M3.0 · Frozen endpoints and baselines | Is a learned-adapter experiment identifiable and meaningfully comparable? | Review the [contract](m3.0.md), quantisation collisions, baseline results and [pre-registration](m3.1-protocol.md) without inspecting reserved groups or training models. |
| M3.0.1 · Representation controls | Does the task require more than identity plus output normalization? | Review the [invertible controls](m3.0.1.md), their [development measurements](m3.0.1-measurement.md), and separate raw shift generalisation from fallback-protected execution. |
| M3 · Learned adapter | Can a direct learned route replace repeated intermediate work? | Fixed-endpoint comparison below, including a no-go outcome if simpler methods win |
| M4 · Multimodal routing | Does a shared representation help select specialists for unfamiliar examples? | Compare typed rules, one frozen encoder and smaller students at equal task quality. Keep raw observations available. |
| M5 · State transfer | When is handing over working memory worthwhile? | Benchmark replay, same-model reuse and a supported cross-model bridge on downstream tasks, including failures and bytes moved. |
| M6 · Acquisition and consolidation | Can AMI identify a missing connection, propose it and decide when to use it? | On a new workload, compare automatic proposals against a fixed registry under the same overall resource budget. |

The milestones describe decisions. A negative result can close a research question and redirect the next experiment. Agent access starts with the CLI. Add MCP tools or skills once the commands and errors have stabilised.

## M2 · Cheap alternatives first

Start with a table of synthetic observations and a second producer computing angles from a known periodic function. Use a separate reference to label held-out values. Compare ordinary interpolation with a constructed piecewise-linear ReLU representation and its equivalent indexed evaluation where applicable. Separate approximation error from disagreement between equivalent implementations. Include wraparound, boundary points and requests outside the fitted interval.

Then compose longitude, distance and a threshold test. Vary the requested tolerance. Track decisions near the threshold and abstain when the available error estimate cannot resolve a case. A sampled maximum alone cannot certify an error bound. Defer any external ephemeris dependency until the synthetic comparison works.

## M3 · Can AMI learn its own cables?

M2.1 supplies reusable orientation and threshold primitives, but does not establish a stable cross-language ABI or certify its numerical allowances. On the measured periodic task, adaptive routing did not beat the analytical route at matched observed decision quality; see [the run record](m2.1-measurement.md). Before training, freeze a task-specific versioned input/output descriptor, coordinate convention, observation identity, uncertainty policy, endpoint revisions, data split and decision/abstention semantics. Independently validate them and compare the learned route with analytical, indexed and existing routes on held-out data. The optional conditional floating-point allowance must not be presented as certified. Freeze experiment endpoints, not the whole evolving registry API.

A proposed adapter is an ordinary versioned module with a narrower claim than its endpoints. Its identity includes the source and target contracts, training recipe, evaluation domain and artifact revision.

### A controlled CPU experiment

1. Generate paired observations of a synthetic scene with two angles. Render each as a small image with two distinguishable pointers. Label it with the exact scene parameters. Group nearby variants of the same scene in one split and reserve a different image resolution and pixel quantisation for a shift test.
2. Freeze a source that emits per-pointer pixel coordinates relative to the centre. The reference route reconstructs angles, then produces sine and cosine features for a fixed receiver. The receiver decides whether the pointers are separated by less than 10°. Require both pointer lengths to be positive. Label boundary cases using the exact scene parameters.
3. Fit a direct mapping from the coordinates to the receiver's features on training pairs. Try a linear map before a small nonlinear model. Compare with the existing route and an analytic shortcut that normalises each coordinate pair. For fixed radius the linear map should suffice. Varying the radius tests whether the shortcut generalises.
4. Give each route identical observations. Use validation data to select a candidate, freeze it, then evaluate once on untouched scenes. Include rare near-threshold cases, wraparound and the shifted inputs. Report class balance, per-class errors, abstentions and disagreement with the original route.
5. Repeat with shuffled pairings as a negative control. If the learned route still appears effective, investigate leakage or a trivial receiver before interpreting results.

This experiment deliberately includes a strong inexpensive solution. If normalisation wins, keep it. That is useful evidence about how AMI should choose connections. Success on synthetic geometry says little about the transferability of arbitrary neural states.

### From a lab result to an automatic proposal

Trace route frequency, elapsed time, bytes moved and failure rates. Identify a repeated expensive path. Collect permitted paired examples in an explicit experiment, keeping endpoint revisions fixed. Evaluate simple deterministic, learned and existing routes under the same conditions. Keep the original path available.

Before fitting, record an acceptable quality margin per critical slice, a resource budget, the primary cost metric and expected reuse count. For the first controlled task, require no additional incorrect or abstained classifications against ground truth on any held-out slice, plus a reproducible reduction in the selected cost. Include fallback work in the candidate total. This gate is empirical and applies only to the tested domain.

If a candidate passes, first run it alongside the existing route without changing returned answers. Invalidate it on an incompatible endpoint revision. Route out-of-domain values and failed checks through the original path. Preserve enough provenance to reproduce a failure and roll back the registry entry.

## M4 and M5 · Two different uses of latent representations

[Qwen3-VL-Embedding-2B](https://huggingface.co/Qwen/Qwen3-VL-Embedding-2B) is a candidate reference encoder for text, images and video. Compare full and reduced output dimensions before training a smaller encoder. Shorter vectors reduce storage and transfer. Measure encoder compute separately. Test routing on paired image and text requests with unseen scene families. Evaluate final answers as well as specialist selection. For audio or other signals, register a suitable encoder with its own space ID.

[LatentPort](https://github.com/LatentPort/latentport) is a candidate for inference-state handoff. The [original study](https://arxiv.org/abs/2609.25053) tested a directed Qwen3.5 4B to 9B transfer with matched state geometry and teacher-forced continuation. Its context recovery metric measures a gain in prediction loss. An AMI experiment should also score free responses and task correctness. Check the exact bridge, model revisions and peak memory before committing compute. Include bridge loading, transfer and receiver time. Do not assume that a text-state bridge supports vision or audio.

## Measurement protocol

- **Correctness.** Define success and tolerances before the run. Count all attempts, failures, abstentions, retries and fallbacks. Keep task families, near-duplicates and generated variants together when splitting data. Report aggregate and worst-slice outcomes.
- **Speed and memory.** Give latency distributions, throughput, CPU RAM and peak VRAM where applicable, plus bytes copied across boundaries. Separate cold start, warm execution and preparation. Report tokens per second only for token-generating tasks.
- **Energy.** Divide total measured joules across all attempts by successful task count. Include failures and retries in the numerator. Record the meter, sampling interval, hardware scope and idle treatment. Use sufficiently long repeated batches. Label a GPU-only reading as such. Report unavailable data or zero successes as `null` with a reason.
- **Amortisation.** If a shortcut costs E joules to prepare, including data collection, training and validation, and saves S joules per successful task at matched quality, break-even is E / S successful tasks when S is positive. If S is zero or negative there is no energy break-even. For example, 3,000 J spent to save 0.03 J per task requires 100,000 successes. Compare this with realistic reuse before the endpoints change.
- **Reproduction.** Save the commit, configuration, seed, data split identity, dependency and model revisions, device, power settings, run order, raw batch summaries and uncertainty across repeated runs. Distinguish measured, estimated and missing values. Never promote a route solely because its output vectors look similar.

## Open decisions

M3.1 development fitting is complete; the [measurement record](m3.1-measurements.md) and [selection manifest](m3.1-selection.json) distinguish candidate selection, mapping evidence and runtime promotion. The wraparound selection slice is under the preregistered minimum, so scientific mapping gates are inconclusive, and the short exploratory timings do not establish promotion. Independent review must preserve the selected artifacts and resolve the underpowered slice without changing thresholds or inspecting sealed groups during this pass. Audit, held-out and distribution-shift groups remain reserved.

The [M3.1.1 review](m3.1.1-review.md) identifies additional abstentions concentrated in nonlinear-shear candidates, investigates exploratory calibration and compares a conditional-normalization wrapper. The [supplementary wraparound design](m3.1.1-wraparound-protocol.md) has not been generated and cannot retroactively satisfy the original selection gate. The [archive](m3.1.1-archive.md) preserves the first-generation artifacts outside Cargo's build directory.

The [M3.1.2 review](m3.1.2-review.md) separates representation accuracy from receiver-level decision reachability and corrects the supplementary design to 32 strata. Its test-only generator and harness remain sealed against production observations pending separate review and authorization. The learned branch of both selected variable-radius nonlinear adapters cannot produce a below-threshold decision with the frozen allowances, though a protected fallback may do so.

The [M3.1.3 readiness review](m3.1.3-review.md) preregisters bootstrap sampling within the fixed grid cells, checks all paired artifact allowances, and rehearses the evaluation using only the independent test namespace. Conditional bootstrap intervals do not resolve sparse or dependent groups, and the supplementary production experiment remains sealed.

How much shared structure should be imposed on independently trained encoders? How should the router trade time against energy when several paths meet the quality requirement? Which capabilities benefit from a learned controller over an explicit plan? Treat these as experiments and keep M1 independent of their answers.
