# L1 | Asking a bounded question

[Registration](l1-protocol.md) · [L2 review](l2-review.md) · [Aggregate measurements](l-results.json)

Build the release binaries and use the [M4 interpreter](m4.md) from the repository root. These examples use supplied synthetic evidence. No camera, model or network is needed.

```powershell
cargo build --release
target/release/ami ask "How many red objects are left of the sphere?" --scene fixtures/language.json
target/release/ami language interpret "Are there no blue objects behind the cube?"
target/release/ami language clarify "Count red objects left of the cube" --scene fixtures/language.json
target/release/ami ask "Convert 1.2 m to cm"
target/release/ami ask "Does the panel satisfy the joint temperature test?" --scene fixtures/l-panel.json
target/release/ami l1 pilot
target/release/ami l1 run 1
target/release/ami l1 review 1
```

The first answer is **2**. The noun phrase identifies object 2 as the sphere. The plan selects its left neighbours, filters red and counts indices 0 and 1. The cube question leaves two references and different counts. The reply keeps both possibilities and asks which index was intended. The panel answer is unknown because the displayed difference is exactly ten degrees and the readings have finite precision.

## Why change the interface?

Run the M4 interpreter on experiments/l_history.py with private E4.2 run 2 present. This replays the frozen records read-only. Among 64 large Qwen typed requests, 50 failed predicate checks, four failed operation checks, one failed reference resolution and two declined. Three executed incorrectly (one attribute difference, two residual goal or scope differences) and four were correct. The 7B postfix alternative had 54 opcode failures, four wrong results at the stack boundary, two length stops, one budget and three reference failures. Small Qwen postfix showed ten relation sequence and seven filter sequence discrepancies among wrong executions. Gemma postfix had four of each plus one remaining wrong goal or scope. One Gemma and two small correct programs failed counterfactual tests. No evidence of a broken B1 executor. These first-difference diagnostics cannot assign unique responsibility for nesting, direction, quantifier scope, decoder or prompt. Output omissions and length stops share a bucket. Free generation also had malformed JSON. Negation and missing evidence require separate controls.

The successful cube count in E4.2 controls used a canonical noun. The rejected generic word in scene16 illustrates a lexical gap. Scene48 executed but bound a different predicate. Substituting known aliases and stripping generic nouns rescued ten rejected 7B typed and two 7B postfix answers. That gives 14/64 typed answer hits including original successes, with no semantic guarantee. At least 23 supplied structures used joins or noninteger equality outside the typed template. At most 41/64 can be expressed by direct structural transcription without adding these constructs. Equivalent shortcuts could exceed that on a particular world. None of these examples entered fresh evaluation.

## Contract and limits

ami.goal.v1 specifies a result sort, operation, target attribute conjunction and optional directed relation to one uniquely identified reference. The parser retains input text and the CLI shows token spans. The compiler validates predicates, evidence availability and requested sort before building backward-only B1 steps. Existential negation applies after filtering. Unique and unresolved references differ. Ambiguity exposes candidate bindings and current agreement, never an authoritative answer. Count alternatives use integers and existential alternatives use Boolean values. The CLI renders final B1 answers as strings. Use language validate with a JSON goal as the request and --scene to check binding without issuing a final answer. Execute and explain give the same trace. Alternatives and clarify expose unresolved choices.

Scenes require ami.scene.v1, a nonempty observation ID, table frame, 1 to 32 distinct IDs, bounded integer x/y and known attribute values. Positive y is front, ties are unrelated. Explicit position and source digest travel with the result. Supplied text has no authentication. The panel adapter binds a timestamp and A/B Celsius rows to the separate E4.2 interval worker. No M4 identity is minted. Conversion supports exact decimal lengths in m/cm and durations in s/min. Unknown dimensions, missing coordinates, unsupported pronouns, frame changes and absent readings have refusal paths. There is no implicit memory lookup, named entity resolution, arbitrary arithmetic language, general temporal algebra or conversation. An isolated word grammar can still misread unusual word order. The CLI adds duplicate-field, scope and size guards after the study. Results below use the frozen research grammar. Neither interface is an action authority.

## Results

The linear goal lifted **11/128** independent CLEVR questions with zero answer mismatches. The 95% image-family bootstrap interval was 3.2–15.4% across 74 families. H1 failed its 50% gate. Grammar recovered six exact goals. On 48 separately selected single-relation count or existential questions, all lifted and 18 matched the grammar. Average compact JSON lengths for goal and explicit plan were 141 versus 147 bytes on lifted broad questions and 175 versus 221 on matched questions. No token equivalence assumed. The narrowly compositional SCAN interpreter got 128/128 unseen add-jump test commands using public primitives and explicit order/repetition rules. This shows deterministic composability in that grammar.

A post-hoc graph validator checks backward dependencies, sorts, scope, arity, domains, joins and comparisons. All 176 supplied programs executed correctly under both B1 and an independent list interpreter. Gold structure and output sort are privileged. This is a representational ceiling. It gives no evidence of autonomous program generation. The graph remains evaluator-only and assumes trusted B1 scenes. Renaming the port label preserved 1,728 generated world outcomes, while removing the descriptor blocked a unit-test request. This is metadata independence only. Neither backend substitution nor unseen capabilities were proven. Keep partial goals and explicit clarification above execution. Use graphs for compositions that cannot be expressed safely with one relation.

Review scope includes the offline B1 CLEVR 1.0 and SCAN releases with attribution and licence notices in [the registry](../experiments/b1_registry.py). No training on those panels. Preparation and cache verification took 5.76 seconds, excluding historical download. Future studies must retire the full inspected pools in [benchmark guidance](benchmarks.md).
