# E4.2 | Original design for matched local inference

The [registered study](e42-protocol.md) and [completed review](e42-review.md) supersede this proposal. The original wishlist below includes measurements that remained unavailable.

Design only. No campaign or model loading in E4.1. Register exact model digests, backend versions, operating points, budgets, sampling and decision thresholds after a disjoint engineering pilot. E4's two completed CPU pairs are feasibility evidence. Do not use them as a representative model baseline.

## Two separate questions

1. Under the same CPU-only budget, how much time, CPU, memory and energy does each system need at matched quality? Disable accelerated layers and verify the backend actually stayed on CPU.
2. With the best practical local configuration allowed for each system, what is the end-to-end quality, latency and energy frontier? Include accelerated specialist paths if available. Separately report the hardware used and compare only common meter scopes.

Inventory actual adapters, dedicated and shared memory, available VRAM under load, drivers, power limits and supported runtimes. Confirm offloaded layers from backend logs and sample per-process VRAM, utilisation and compute activity during encoding and generation. A detected GPU or reserved VRAM alone does not establish offload. Record partial offload, fallback and paging separately. Verify residency across repeated requests, log eviction and exclude no crashes or timeouts from coverage.

## Matched evaluation

### Proposed text-only baseline for L1 and L2

In both CPU-only and hardware-optimised conditions, give each system the same structured scene serialised as text and the original natural-language question. Withhold images, reference programs, answers and evaluation traces. Freeze the scene schema, object order controls, prompt, answer format, token bounds and refusal criteria before testing. Score exact answers, unsupported questions, invalid outputs, group-level coverage, latency, memory and energy including serialisation and parsing. Record direct answer and typed-program generation separately where supported. Charge downstream validation and execution. A system without a translator may abstain. A supplied-program control measures execution separately.

Use fresh groups after all previous campaigns, with template and paraphrase splits where available. Keep those groups separate from subsequent L training and reserve independent replication groups before viewing answers. Test ties, negation and relation direction. Later compare against L1 and L2 at matched scene access. L3 introduces perceptual uncertainty separately. Design only.

Freeze synthetic instrument families, unseen values, ambiguous inputs, correlated repeats, confidence faults and transitions by group. Separate exact transcription from interval decisions and protected provenance. Give both sides identical images and constraints, score against independent labels and charge any parser, adapter, validator and retry. No ground truth in prompts. Refusal is an outcome. Report accuracy, false confident claims, coverage and cost per correct decision. Require matched error and coverage margins with clustered intervals before claiming efficiency superiority.

Tune backend, thread count, context, GPU placement, quantisation, resolution, crop strategy, output format, prompt length and batching on development only. Verify quantised variants retain the same quality contract. Record image dimensions, visual token count where exposed, text input and generated tokens, encoder, prefill, decode, copies, transport, startup, queue time and total latency. Keep unavailable stages unknown. Measure cold loads separately from warm persistent sessions. Randomise paired blocks, vary demand and batch size, monitor thermal drift, include sustained and intermittent sessions and report p50/p95, throughput and break-even.

Integrate supported GPU board power over synchronised windows, compare CPU package counters separately, and prefer a calibrated wall meter for system energy. Avoid double counting integrated GPU or overlapping rails. Include idle baselines and raw gross totals, long enough batches and counter resolution checks. Keep private material local. No external services without explicit authorisation. Stop at registered time and energy budgets, retain censored trials and checkpoint complete blocks.
