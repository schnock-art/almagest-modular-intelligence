# O1 | Can the Nodians see what they drew?

**Yes, within a small geometric vocabulary.** A blind pixel observer detected 72 failures beyond the geometry check. Combined repair recovered 190 of 192 damaged drawings. Rebuilding recovered all 192 at lower observed package expenditure. Keep reconstruction as the first baseline for cheap, reproducible scenes. A transient injection disappears on rebuild. These results say little about a renderer that repeats the same mistake.

[Registration](o1-protocol.md) · [Aggregate measurements](o1-results.json) · [Trace with both scenes, observations, verdicts and nanoseconds](o1-gallery/history.json)

## A first exhibition

| Controlled oversized stroke | After local feedback |
|---|---|
| ![Upper left red disc has a broad ring crossing the blue frame](o1-gallery/before.svg) | ![Five separate red discs inside the blue frame](o1-gallery/after.svg) |

The request was “Draw five red circles inside a blue square without overlapping.” Logical radii passed. The 52 px stroke added a roughly 68 px outer component around a 16 px centre. The first development rule accepted the centre and left the ring. Gallery 1 preserves that failure locally. The pre-freeze revision required unambiguous visual support. Gallery 3 replaced the first mark and passed after one revision. The trace renames local filenames for portability. This is a deliberately damaged drawing.

| Rotational motif | Seven-point star | Network |
|---|---|---|
| ![Twelve coloured petals](o1-gallery/motif.svg) | ![Gold star outlined in navy](o1-gallery/star.svg) | ![Eight connected vertices](o1-gallery/network.svg) |

Also open the [rings](o1-gallery/rings.svg), [three-sample plot](o1-gallery/plot.svg) and [synthetic table map](o1-gallery/highlighted.svg). The plot maps index to 24 + 104i and value to 128 − 13y. It illustrates shape only. The map reflects and scales the table y axis. Gold identifies Ada and Bo. These are editable AMI constructions using passive primitives and ordinary trigonometry. No generative model participated. Gallery checks outside the red-disc curriculum establish replay and visible ink only. The post-study map checks selected centre colours.

## Reproduction

Start with [M4](m4.md), Python 3.12 and cargo build --release. Install the pinned rasterizer into a dedicated directory. Use new names and numbers for new work. The existing workstation retains run 1. Review reads its original private checkpoints. For an independent checkout run the full command before reviewing. The study creates thousands of small files under target/o1. A single named creation never replaces a file.

```powershell
uv pip install --python target/m4-env/Scripts/python.exe --target target/o1-lib resvg-py==0.6.0
$ami = ".\target\release\ami.exe"
& $ami output inspect
& $ami ask "Create a CSV containing both temperature readings and their difference." --out sample.csv
& $ami output verify panel --out sample.csv
& $ami ask "Create a JSON report describing the objects in this scene." --out scene-report.json
& $ami output render statistics --out stats.txt
& $ami ask "Draw five red circles inside a blue square without overlapping." --out lesson.svg
& $ami draw verify "Draw five red circles inside a blue square without overlapping." --out lesson.svg
& $ami draw "Place eight equally spaced points around a circle and connect consecutive points." --out octagon.svg
& $ami draw "Draw three concentric circles." --out circles.svg
& $ami draw "Draw a graph of the supplied numerical values." --out line.svg
& $ami ask "Highlight the red objects left of the sphere." --out map.svg
& $ami o1 gallery 11
& $ami o1 pilot 4
& $ami o1 run 1
& $ami o1 review 1
target/m4-env/Scripts/python.exe experiments/audit_o1.py 1
```

Ordinary creation emits its trace to stdout. Gallery stores a history and a unique final SVG filename. Repeating run 1 checks the frozen key and skips completed blocks after warm-up. It can create new warm-up files. Pilot 1 and 2 belong to earlier code. Run key 5453f45d533269e3996dc775772921067ca638e7e0ebafc4f92ad958055f1f7d. Use the registration commit deb435b as the reference. Keep Python assertions enabled. Filenames and measured times vary. The audit key uses Windows path separators.

## Scope and design choices

L1–L3 motivated separating intention, binding and effect. A request for a count can survive differing references in the two-sphere fixture. An overlay requires IDs and therefore clarification there. Missing conditions are refused. English is a small grammar over built-in examples. Panel data are synthetic A 16.2 and B 35.6 degrees Celsius with ±0.05 intervals and absolute difference 19.4 ±0.1. No live observation is implied. The original M4/L3 regressions run separately.

A1/A1.1 and A2 informed numeric constraints and typed compatibility. This reference uses Python math, existing AMI evidence utilities and OpenCV. It does not call the Rust A1.1 planner. Layouts use axis spacing, radial trigonometry, a bounded span search and a small dependency resolver. Explicit coordinates replay the solver. The authored and composed routes choose other spans or phases. The verifier allows different solutions. The passive subset includes lines, polylines, rectangles, polygons and circles with baked transforms. No general curves, text, recursive expansion or external references. The solver can refuse feasible layouts beyond its search. The post-study overlay reuses L3 selection and the supplied scene.

A3, A4 and retention studies motivate separating transfer, identifier agreement and effect authority. M5 motivates comparing fresh plans, checked reuse and adaptation. E1–E4 supply physical windows and the cost question. B1 exclusions stand. There are no new public data or external model calls. All development, pilot and full combinations are consumed. This is an internally audited engineering census, without independent human replication.

## Outcomes

**H1 passes on the finite panel.** CSV 12/12, JSON 12/12 and text 12/12 reconstructed exactly after publication. Six families each supplied two scales. Each family passed 6/6. The consumer rejected 276/276 mutations across all three formats, with zero clean rejections. Value, units, frame, swapped IDs, missing row, duplication and truncation each contributed 36. Lost signs contributed 18 and missing intervals six. Corruptions used in-memory byte variants. CSV uses prefixed JSON cells and repeated report metadata for formula safety. It needs a decoder. TXT is a labelled JSON-lines-like display. The audit also reconciled three readers and recomputed row evidence digests. Matching a source says nothing about the source's truth.

**H2 meets the registered gate with a weak comparator.** Search, adapted table prefix, checked cache and authored routes each equalled direct bytes 36/36. The fixed development allowlist refused 36/36 by design. Search gains 100 points against that list and zero against authored routing. Held-out combinations share one row contract. Source adapters and primitives are hand supplied. This tests route assembly, without establishing autonomous learning, novel schemas or persistent memory transfer.

**Construction and H5.** Authored, explicit, composed and search each passed 24/24. Simple rows and columns passed 12/12, grids and orbits 12/12. No naturally failing first pass. Language matched 12/24 typed goals, 3/6 in every family. Arrange passed and Sketch failed. Language success is parse agreement paired with successful typed execution. The verb was intentionally confounded with parity. Only one unfamiliar verb was tested. The grammar knows the layout words. This is neither a blind language sample nor evidence for a general 50 point gap. Impossible packing, ambiguous language, absent conditions and incompatible sinks are separate controls.

**H3 and H6.** Geometry flagged 120/192 failed starts, missing all 24 each of stroke, white-on-white and wrong colour. It caught displacement, collision, occlusion via extra cardinality, omission and viewport clipping. Pixel and union flagged 192/192. All three accepted 24/24 clean. Detector accuracies were 144/216, 216/216 and 216/216. Union gained 37.5 points over geometry in every layout and none over pixels. This detector checks red regions, rough size, separation and containment. It cannot generally infer identity or certify arbitrary drawings. The independent scorer parses vectors and checks layout and disc support with a one pixel antialias band. Both paths share resvg. Exact replay is required before rasterisation through the CLI.

**H4.** All policies started with 24/216 successes. Results include all failures, verification by the external scorer and clean controls. Time and energy windows exclude the external adjudicator.

| Policy | Recovered /192 | Final /216 | Attempts | Wall s | CPU s | Package J | J/final success |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single | 0 | 24 | 216 | 1.753 | 0.984 | 48.82 | 2.034 |
| Geometry | 120 | 144 | 336 | 2.508 | 1.578 | 72.82 | 0.506 |
| Pixels | 166 | 190 | 408 | 4.276 | 2.781 | 125.56 | 0.661 |
| Combined | 190 | 214 | 408 | 4.234 | 3.125 | 133.24 | 0.623 |
| Blind paint order | 0 | 24 | 648 | 6.799 | 3.047 | 192.84 | 8.035 |
| Fresh | 192 | 216 | 432 | 3.548 | 2.000 | 98.84 | 0.458 |

Pixel repair gained 86.46 points on failures. Combined gained 98.96 points over blind. The first retry alone produced the same success counts. Blind spent its full ceiling. Fresh and blind changed all 24 clean starts unnecessarily. No policy broke a clean goal. Pixel repair left the white occluder on 24 cases. Combined could remove the excess layer. Both missed the six-disc row and column with stroke overflow. A merged component's centroid moved beyond the one pixel association threshold while a smaller region still supported the intended slot. The repeated state stopped repair. Preserve these counterexamples. Individual broken subconstraints on already failing starts were not separately counted.

The independent contour audit checked 2,448 SVG attempts and all 36 reports. In 48 blind occlusion revisions the contour test saw the right discs while the vector retained an extra layer. This yields visible recovery on 24 blind endpoints under the weaker criterion. The registered joint test still fails them. Even crediting these endpoints, combined gains 166/192 over blind. Pixel correctness alone cannot certify editable structure.

Four layout families each contributed 48 injected starts. Combined recovered 47–48 in each. Leaving any one family out gives 142–143/144. The other three primary gates are unchanged by dropping any one applicable family. No independent sampling of colours, counts or filenames is assumed. These ranges measure sensitivity within the finite set. They are not population confidence intervals. No significance tests or post-hoc gate changes.

## Economics and recommendation

Windows 11, Intel Core Ultra 9 275HX, 32 GB, M4 CPU environment, release CLI. Gross E1 package counter across all 12 report and 24 visual blocks gave 18.55 and 699.58 J over 0.594 and 24.166 s, CPU 0.453 and 13.938 s. The report workload used 0.515 J per verified output including controls. Nested policy windows are subsets. Do not add them again. The scorer's timed calls added 5.849 s outside those windows. Peak working set 83,443,712 bytes, separate warm combined Python allocation high-water 1,536,864 bytes. Native allocation totals, GPU energy, battery draw, adjudicator energy and end-to-end lifetime joules including restart and audit are unavailable. Short windows, nested monitoring, disk flushing, background load and coarse CPU ticks limit inference. No replicated physical savings claim.

Reports totalled 23,929 bytes and SVG attempts 1,892,511 bytes. Report source preparation took 2.85 ms, including fixture access and arithmetic together. Delivery took 495.46 ms and consumption 2.75 ms. Visual language took 1.13 ms across 24 requests. Construction totals for authored, explicit, composed and solved were 0.195, 0.261, 0.556 and 0.481 ms. Combined spent 4.56 ms constructing, 12.36 encoding, 2,854.61 publishing and reading, 836.08 rasterising, 151.01 observing and 4.01 repairing. Raster plus observation averaged 2.42 ms per attempt against 0.021 ms per initial construction. File costs dominate. The trial deliberately persisted every attempt.

H7 is conditional. Median planning over 200-call batches was 2.401 µs search, 2.074 adapted, 0.682 checked reuse and 0.365 authored. Ignoring insertion, search then reuse beats repeated search on request two. For maintenance cost M µs require more than M/1.719 repeats after discovery. Authored lookup was faster throughout. No storage lifecycle was measured. Prefer authored routes where available.

Keep mandatory authority, evidence and semantic checks. For consequential visible claims require actual raster verification. For a typed report with no visual claim use a semantic reader. On this fault-heavy panel fresh rebuilding used 34.4 fewer observed package joules than combined and recovered two more, while always rebuilding also wasted work on clean cases. Measure persistent failures, rare faults, expensive construction and mixed evidence before changing defaults. Advance to bounded O1.6d with these controls.

## Verification ledger

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (120 passed), cargo build --release, ami list, plan and run converted, expected frame/time failures and ami bench --iterations 100000. Median ns per pair were 229.71 inline, 239.03 reused and 272.00 with planning. Preconstructed values were 6.75, 80.83 and 90.81. Ran unittest discovery under perception (10 passed), isolated experiments with Python 3.12 and NumPy 2.3.5 (101 discovered, one optional OpenCV skip), and all four O1 tests in M4. Ran a2_audit, r1_audit, audit_e41, a3_audit, m5_audit, a4_audit, a41_audit, e42_audit, l_audit, l_verify, l21_audit and l23_audit using historical run numbers. The two red object regressions returned 2 and the image panel returned 19400 milli-degrees. Ran O1 pilots, full run, review, independent audit, gallery, CLI creation, refusal, collision and readback. Compare reproduced the aggregate byte for byte.
