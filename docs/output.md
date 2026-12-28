# O · Output, action and environmental interaction

Proposed research programme · [Roadmap](research.md) · [Language](language.md)

The input channel does not determine the requested outcome. A spoken question might request a file. A structured observation might call for a spoken warning. A generated script and its execution are separate outcomes.

## Evidence from L3 and a proposed interaction contract

[L3](l3-review.md) showed how a count can be justified while a unique binding remains unavailable. In a common image frame, horizontal left-of sets are nested, so equal counts imply equal membership. The example below requires distinct local orientations or another explicit change of frame. L3 tests opposite headings in a symbolic probe. It grants no output capability.

Before O1 freeze a versioned, immutable interaction manifest with a content digest and separately trusted authorization. Specify schema digests, allowed input sources, audiences and output modalities, read-only capabilities, resource limits, permitted effects, destinations, environment and dependency pins. Default to no effects. Validate compatibility before execution and again at delivery, pin source revisions and refuse when qualifiers cannot survive a conversion. Record the manifest, evidence dependencies, choices, unresolved alternatives and verification in the audit trail. Updating a model, route or cached plan inside that envelope must never expand its permissions. An explicit migration requires a new manifest, review, compatibility tests, replay of negative cases and invalidation of old permissions.

For O2 compare a disposable VM, restricted container and a sandbox manager such as OpenShell against the same threat model. Evaluate process, file, network, credential and device boundaries, CPU and memory ceilings, denial auditing, reproducible images, interrupted effects and recovery. Test denied egress and writes, stale authority and cross-run leakage in isolated fixtures before considering any action interface. Product choice and isolation guarantees remain open. No sandbox infrastructure, renderer or external action is introduced here.

## O1 · Typed results and digital artefacts

Begin with an existing verified result. Keep these decisions separate.

1. **Goal.** Record the requested result, audience, destination, fidelity, user preferences and permitted effects.
2. **Evidence.** Carry typed values, units, object bindings, uncertainty, provenance, observation revision and unresolved references.
3. **Representation.** Select a supported rendering such as text, speech, a table, JSON or CSV. List what each rendering can preserve. Keep a machine-readable trace available subject to the same access limits.
4. **Delivery.** Check the current interface, privacy, destination and permissions at delivery time. Never infer permission from device availability. If a requested channel cannot preserve essential information, offer a compatible alternative or ask.
5. **Verification.** Compare the result with an independent consumer or round-trip reader. Verify the requested effect separately. Distinguish prepared, delivered, executed, verified, refused and failed outcomes.

First compare a fixed renderer, explicit user selection and a bounded planner over registered converters. Hold out converter combinations and vary available interfaces independently of the task. Restrict actual writes to disposable test directories. Simulate voice availability and privacy constraints before any live speech experiment. Test unavailable channels, interrupted writes, collisions, stale destinations and retries. Count lost qualifiers, duplicate effects and incorrect deliveries alongside correct outcomes, latency and energy.

### One scene, three goals

Two possible spheres each have two red objects to their left, but the object sets differ. Keep both interpretations alive.

| Request | Required behaviour |
| --- | --- |
| How many? | Return two if the complete set of supported interpretations agrees. Preserve ambiguity. |
| Save the object IDs to a CSV. | Ask which sphere before preparing a unique list. Check the destination separately. |
| Move the leftmost qualifying object. | If targets differ, clarify. Even a unique target requires fresh grounding and separate action authority. Use simulation only. |

## Can AMI build its own output procedure?

Give the planner typed primitives for selection, projection, encoding and validation. Withhold the complete target recipe. Test whether it can compose a new route to an unfamiliar requested schema, reject incompatible routes and preserve units, evidence and uncertainty. Compare with authored pipelines and independent construction. Charge search, verification, failed attempts and reuse. Composition of supplied primitives is distinct from acquisition of a missing primitive. Reserve the latter for M6 + R5. A retained plan never carries permission to repeat an effect.

## Subsequent stages

| Stage | Question |
| --- | --- |
| O2 · Software effects | Can AMI distinguish preparing a file, folder, script or command from applying it in an isolated workspace? Verify changes and rollback limits. |
| O3 · Planning | Can it choose an authorised sequence, detect partial failure and stop or recover without duplicating effects? |
| O4 · Simulation | Can it use observations to check whether a simulated action achieved the requested state? |
| O5 · Physical interaction | Separate future hardware study requiring device-specific safeguards, limits, supervision and independent stop controls. |
| O6 · Adaptive selection | Can feedback improve action and interface choice at matched safety, fidelity and resource budgets? |

L7 studies linguistic realisation and dialogue. O studies whether the requested result reached the right recipient or changed the intended state. Neither branch requires every result to pass through language. No runtime policy or device access is enabled here.
