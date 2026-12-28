# L3 | What can the language route see?

[Protocol](l23-protocol.md) · [Measurements](l23-results.json) · [L2.2](l22-review.md) · [Output proposal](output.md)

**A controlled image can now answer a bounded question.** Reliability depends heavily on the evidence source. The glyph experiment was clean. The instrument experiment still produced confidently incorrect readings. Keep image interpretation opt-in. Proceed to O1 only with constrained results, explicit uncertainty and refusal tests. No action authority follows.

## Try the development fixtures

Use PowerShell from the repository root with the [M4 environment](m4.md). Demo renders two synthetic PNGs under target/l3-demo. No camera or remote inference.

```powershell
cargo build --release
.\target\release\ami.exe l3 demo
.\target\release\ami.exe ask "What is the temperature difference between the two instruments?" --image target/l3-demo/panel.png
.\target\release\ami.exe ask "How many red objects are left of the sphere?" --image target/l3-demo/scene.png
.\target\release\ami.exe ask "How many red objects are left of the sphere?" --scene fixtures/language.json
.\target\release\ami.exe l3 pilot
.\target\release\ami.exe l3 run 1
.\target\release\ami.exe l3 review 1
.\target\release\ami.exe l3 trace 1 --case 0
```

The panel answer is 19,400 milliC (19.4 Celsius degrees), absolute difference with a rounding interval of 19.3–19.5. Both scene commands return two. An image answer retains the original question, span, goal, required rows or visual features, source hash, revision, readings or detected components, unknowns, candidate indices, units and timing. Engine startup is reported separately. A local file is treated as a supplied snapshot. Capture time, completeness and orientation cannot be authenticated from its pixels. Local age zero denotes ingestion. Never rely on the result to operate equipment.

M4 reads one labelled Celsius reading in each half of a tightly framed panel. The adapter uses M4 row provenance and A2 decimal envelopes. It evaluates interval conditions with three-valued logic. These are research decisions, not authenticated A2 receipts. The fixed question grammar supports individual temperatures, absolute difference, ordering, maximum, threshold and joint predicates. OpenCV handles separated colored circles and squares as sphere and cube glyphs, using component centers and image axes. This does not recover 3D shape, occlusion, object pose, arbitrary layouts or CLEVR image semantics. Empty visible coverage cannot establish world absence. Arbitrary images may violate assumptions silently.

## Paired evidence

Each arm covers the same 1,152 requests. The first 96 scenes have eight instrument questions each. One deliberately unsupported wording tests refusal. The other 96 scenes have four spatial questions each. All are synthetic. The pixel arms actually ran Tesseract or component extraction with no generator labels. Evidence was reused across questions within a scene. Bounded rendering, a known two-row layout and fixed vocabulary are substantial advantages. The degraded structured arms use controlled metadata and row changes only.

| Arm | Display correct /768 | Glyph correct /384 | Total correct | Issued | Wrong issued |
| --- | ---: | ---: | ---: | ---: | ---: |
| A supplied world and goal | 768 | 384 | 1,152 | 1,152 | 0 |
| B supplied world and text | 672 | 384 | 1,056 | 1,056 | 0 |
| C degraded supplied world and goal | 24 | 0 | 24 | 24 | 0 |
| D degraded supplied world and text | 24 | 0 | 24 | 24 | 0 |
| E pixels and goal | 369 | 384 | 753 | 792 | 39 |
| F pixels and text | 328 | 384 | 712 | 741 | 29 |

Language matched 1,056 goals and refused the remaining 96. Supplied versus acquired accuracy fell by 344/1,152 or **29.86 points** for natural language, paired 98.75% interval 22.74–36.89 points. With privileged goals the drop was 399/1,152. E and F each preserved 21 interval unknowns, which count as correct only where the oracle is unknown. F was correct on 712/741 issued decisions including unknowns. E versus F mixes language abstentions with perception errors and cannot be interpreted as 41 pure semantic mistakes. Independent checks replayed all 792 issued E outcomes and compared all supplied results. Masking, mirrored, rotated and resized drawings do not show camera-world invariance. We transformed the reference coordinates with the pixels. Object-relative queries require orientation metadata.

### H3 failed its clean coverage criterion

A separate fault acquisition applied masks on three of eight index strata and controlled stale, incomplete, incompatible-frame, conflict or revision indicators. The protected arm rejected all 1,152. The unprotected diagnostic issued 664 and got 42 wrong against the original scene. Wrong acceptance fell from 42 to zero, relative reduction 100% [100%,100%]. All 622 coincidentally correct fault answers also lost authority. With the same damaged images but flags removed, 39/557 issued answers were wrong. This identifies dependence on trustworthy metadata. It does not demonstrate automatic detection of stale or hidden content. The clean F coverage of 741/1,152 (64.32%) had interval 57.03–71.61%, below the required lower bound of 65%. Source clusters were resampled within modality, leaving fixed templates and one workstation outside the interval.

M4 exact whitespace-normalized rows by reported OCR confidence were 17/23 below 50, 44/68 at 50–79 and 72/101 at 80 or higher. This small sample does not justify interpreting confidence as a calibrated probability. Correlated crops share one source. A correct-looking read can fail even at high confidence. Document detection, unconstrained orientation, overlapping instances and arbitrary perspective remain unsupported. No fresh VLM benchmark was justified by the new goals and unmatched evidence privileges. E4.2 remains historical.

### H4 passed for a count on bounded symbolic scenes

The 256 two-reference scenes used known coordinates and simulated cooperative replies. Always selecting the first reference was wrong 89 times. Both bindings were retained on every trial. Full agreement allowed 65 answers without a follow-up. The other 191 required a question. This reduced questions by **65/256 (25.39%)** relative to always asking [18.75%,32.42%]. All 256 were correct after ideal clarification. A separately exercised ideal reply resolved 256/256, including 191/191 needed cases. All 1,280 malformed, ambiguous, unavailable, contradictory-token or revision-changed replies were rejected. The diagnostic also generated prompts on agreement cases to test the reply contract. The measured 2.82 ms total covers candidate evaluation and ideal round trips, excluding human time. No human interaction was measured.

In one global left/right frame, qualifying sets are nested. Equal counts force identical membership. The [local frame probe](../experiments/l3_interaction.py) gives the two spheres opposite headings. Both see two qualifying objects on their own left, with different IDs. A count can retain both bindings. Identity, list and hypothetical target questions need clarification. An incomplete reply can be followed by a valid ID only under the same observation, goal and frame. The probe produces no effects. Agreement never grants authority to act.

## Goal-directed acquisition

The registered stream shuffled four goals over 48 panels twice, 384 requests. Source hash, revision and required rows scope the reuse key. All three paths include digest computation, observation planning, validation and response serialization. No rendering, disk load or interpreter startup. The engine's cold initialization was 28.45 ms.

| Path | OCR rows | Wall s | CPU s | Gross package J | Correct / issued | Wrong |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| Complete | 768 | 3.629 | 3.734 | 116.92 | 198 / 216 | 18 |
| Selective | 480 | 2.319 | 2.406 | 74.91 | 248 / 270 | 22 |
| Valid reuse | 192 | .989 | 1.031 | 32.50 | 248 / 270 | 22 |

Median perception share was **96.32%** of the complete warm display pipeline, 93.31% selective and 0.42% with reuse. Full median/p95/p99 latency was 9.39/10.06/11.15 ms. Median planning including hashing took 308 microseconds, perception 9,046, validation and decision 22, formatting 15. Throughput was 106, 166 and 388 requests/s respectively. Package J per correct was .591, .302 and .131. Peak process working set was about 144 MB. NVML cumulative deltas implied roughly 510 W in the full window despite sampled peak 15 W. Exclude GPU energy as inconsistent. No whole-machine measurement.

**The original full versus selective comparison failed equivalence.** There were 58 different results. Complete processing could reject a request because an irrelevant row failed validation. Selective processing also issued four more wrong answers. Valid reuse exactly matched selective. A post-hoc control processed both rows and validated just the requested ones. First diagnostic comparison confused Python tuples with deserialized lists on 146 intervals. Repeating with canonical wire comparison gave zero differences across 384, 3.625 s and 117.32 package J versus selective 2.319 s and 74.91 J. This suggests about 36% time savings at matched serialized results in this stream. Single fixed-order windows, no general economic guarantee. Reuse only applies to the same bytes and revision, never to a later capture merely because its answer looks similar.

The [review commands](l22-review.md) include combined audit and cost reproduction. Raw records remain under target/experiments/l3/1. No production policy changes, physical actions, training or O1 implementation.
