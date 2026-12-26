# R · Retention, memory and experience

Proposed research branch · [Roadmap](research.md) · [External benchmark plan](benchmarks.md)

**Question.** When does retaining experience improve future decisions enough to justify writing, retrieving, validating and sometimes forgetting it? Start with explicit typed access and lifecycle rules. Test whether useful associations and retention policies emerge through experience. Keep the existing component stores until a shared interface demonstrates a benefit.

## What E4.1 changes

This review uses the [registered gates](e41-protocol.md), [aggregate record](e41-measurements.json) and [scientific review](e41-review.md). The 520 draws cover 26 recipe clusters on one workstation. The 260 replayed lifetimes and 58 physical windows answer different questions.

| Finding | Consequence for memory research |
| --- | --- |
| H1 supported. 277/278 resolved calls were correct, with 30 further resolved cases skipped and 23 calls on 212 ambiguous cases. | Keep a fresh timing baseline. Compare at matched coverage. The 99.64% conditional result cannot establish superiority over a forced choice. |
| H2 supported. Adaptive forecast error fell from 32.62% frozen to 11.78%. All 26 alternative-only improvements escaped observation. | Track what a profile describes. Stable service provides no fresh evidence about an unused alternative. Separate validity checks from paid probes. |
| H3 inconclusive. Mean saving 0.99%, adjusted interval −3.27% to +5.91%. Rejected trials consumed 5.15 of 7.99 investigation seconds. | Test a memory of rejected trials. Keep never and once as controls. Report equal-lifetime savings and aggregate expenditure separately. |
| H4 rejected. A binding budget saved 0.574 looks per episode but lost 5.38 points correct and added 5.19 points wrong. | A lookup cannot turn correlated evidence into confirmation. Compare redundancy checks against always reacquiring. Require separate error and coverage gates before claiming efficiency. |

## R1 · Minimum testable memory

Inventory existing A2 plans, M3 adapters, M4 observations and E-series profiles. Distinguish working state, episodic outcomes, semantic facts, procedures, perceptual evidence and resource histories by role. A role need not have its own database. Begin with one bounded store of intervention outcomes and references to underlying evidence. Use the existing typed ports, a deterministic in-memory reference and an optional local snapshot for restart tests.

**Contract.** Record identity, schema and revision, task and split namespace, source and dependency revisions, input scope, units or frame where applicable, provenance and correlation group, observation time, uncertainty, validity conditions, permissions, retention budget and resource cost. Support recording, lookup, checking applicability, superseding, expiring, deleting and replaying. Distinguish a miss, stale entry, conflict, incompatible context and refused access. Preserve a permitted audit trail without copying deleted payloads. Invalidate dependent conclusions on revision or deletion. Keep plans separate from bound values.

**First experiment.** Can remembering a rejected trial avoid paying for it twice without suppressing a later useful alternative?

1. Freeze sequences of recurring workloads with stable negatives, genuine improvements, changed hardware or versions, unrelated near matches and silent alternative-only changes. Pair each policy on identical histories. Give only the evaluator future outcomes. Use E4.1 for development and fresh sequences for confirmation.
2. Compare no history, never investigate, investigate once, fixed expiry, exact context lookup and bounded revalidation. Include a simple cache with the same byte budget and a hindsight reference for scoring only. Keep the investigation rule fixed when isolating the effect of memory.
3. Measure repeated avoided trials, useful alternatives missed, time to rediscovery, stale hits, false matches, abstentions, tail loss and bytes retained. Charge failed lookups, writes, storage, validation, probes, eviction and restart. Measure physical energy on matched windows independently of replay time.
4. Test cold start, restart, conflicting observations, rollback, deletion and cross-split isolation. Require zero prohibited reads and zero invalid protected decisions. Preregister quality margins, minimum worthwhile savings, resource ceilings and paired cluster intervals before confirmation. A working contract can pass while economic usefulness remains inconclusive. Keep the simpler baseline if the policy fails its gates.

## Subsequent questions

| Stage | Experiment | Evidence required |
| --- | --- | --- |
| R2 with A3 | Retrieve transferable plans from prior domains. Compare explicit mappings, compiler, exact lookup and indexed retrieval. | Fresh target groups, deceptive unit and frame matches, retrieval cost, negative transfer and protected correctness. |
| R3 with M5 | Vary retention, expiry and forgetting under resource limits. | Compare fixed lifetime, recency and frequency policies at equal budgets. Measure lost reuse and reacquisition cost. |
| R4 with A4 | Derive semantic abstractions from episodes. | Independent examples, counterexamples and traceable source support. |
| R5 with M6 | Consolidate validated procedures into reusable capabilities. | Preservation, repair cost, reversible changes and lifetime benefit over storing the original episodes. |
| R6 after R5 | Exchange permitted memory between instances. | Compare independent discovery, result sharing and capability transfer. Reject incompatible revisions and duplicate evidence. Measure verification and transport. |

Each stage is conditional on the preceding evidence. No shared database, learned routing, automatic forgetting or cross-instance exchange is enabled by this plan.
