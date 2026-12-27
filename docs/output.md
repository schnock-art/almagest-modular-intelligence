# O · Output, action and environmental interaction

Proposed research programme · [Roadmap](research.md) · [Language](language.md)

The input channel does not determine the requested outcome. A spoken question might request a file. A structured observation might call for a spoken warning. A generated script and its execution are separate outcomes.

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
