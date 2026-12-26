# A1 | Foundational modules on the reference CPU

**Proceed to a bounded A2 comparison.** One typed program can join these five families while preserving false, unknown, refusal and failure. Sharing the predicate result worked. Sharing an unqualified numeric or spatial representation would have erased information. The execution results support reuse on fixed inputs. They do not establish a benefit for changing observations.

[Preregistration](a1-protocol.md) committed at 0701d11 before evaluation on base c1418a3. [Agent guide](a1.md), [architecture review](architecture.md), [measurement summary](a1-measurements.csv).

## Correctness and reuse

H1 passed after correcting an error in the independent test oracle. The initial undirected cycle oracle incorrectly accepted equality in edges + connected components >= vertices. A forest has equality, including the isolated single vertex. The corrected strict inequality distinguishes cyclic graphs. The implementation was unchanged. All 4,240 simple labelled graphs with one to four vertices then agreed with the independent closure and component checks, including every ordered endpoint pair, shortest length and witness edge. The implementation uses queue search and depth-first colouring. A 16-node chain checks the witness capacity.

Tests enumerate all nine pairs of three-valued inputs for conjunction and disjunction, 225 pairs of small integer intervals with enumerated sums and comparisons, closed square intersection and point containment cases, and 441 affine substitution cases with equivalence checked at two distinct inputs. They cover missing bounds, inverted intervals, incompatible units, frames, schema, domain, invalid indices, duplicates, overflow and limits. A deliberately overflowing first expression followed by a port mismatch establishes the ordering of plan rejection before execution. CLI checks compare inspected and executed requests and output kinds, source IDs and expected results. This is a same-author independent algorithmic check. No external peer review or general formal proof is claimed.

H2 passed for the hand-authored examples. The instrument task uses seven steps, the route eight and the warehouse ten. Across these 25 placements there are 14 distinct operation kinds. Interval, above and and appear in all three. Point, region and contains occur in two. The same evaluator runs each file. No fixture recognition exists in the library. The separate benchmark specialises one known layout deliberately. The 22-operation catalog required 604 Rust source lines across the two library files, 47 lines of library wiring and CLI changes, 411 Rust test lines and a 149-line benchmark worker. Counts include whitespace and comments. These are authoring proxies, not labour estimates. There was no training, autonomous abstraction discovery or learned transfer.

## Matched execution costs

The benchmark cycles three preconstructed requests with analytical false, unknown and true outcomes. It adds even numbers of negations to the instrument predicate. Both paths retain the same intermediate values and consume the final answer and borrowed source. Before each cell the worker compares every intermediate. Every timed execution checks the expected truth and source binding. The handwritten path assumes fixed wiring, known present intervals and these specific generated layouts. It uses the same planner for admission. Reused arms borrow already checked requests. Fresh arms include that validation each time. Planning alone checks the request without producing a task answer.

| Extra negations | Plan ns | Direct checked once ns | Modular checked once ns | Direct fresh ns | Modular fresh ns | Paired modular saving % [ranks 3,10] |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 43.87 | 26.90 | 29.32 | 71.47 | 70.74 | 58.50 [58.08,58.68] |
| 4 | 65.31 | 27.72 | 31.86 | 93.93 | 95.52 | 66.66 [66.50,66.81] |
| 16 | 127.20 | 30.91 | 40.84 | 159.64 | 172.37 | 76.30 [76.22,76.62] |

H3 passed at all depths. The shortest reused modular path sustained 34.1 million tasks/s versus 37.2 million direct. With 16 extra steps it sustained 24.5 million versus 32.4 million direct. Sixteen added negations cost 11.52 ns more in the generic execution loop and 83.34 ns more in planning. These are amortised scalar task times from serial batches. They include common harness costs and compiler optimisations. They do not measure isolated request latency, graph search performance or CLI startup. Replaying identical data is an upper opportunity for reuse. A result cache could also avoid the work in this narrow scenario.

There are no heap allocations in the timed paths by structural inspection. Input vectors and strings are created before timing. Both answer paths use 32 fixed 40-byte value slots, 1280 bytes of logical storage. Seven, eleven or 23 meaningful slots represent 280, 440 or 920 bytes. A plan occupies 392 bytes, a receipt 1312 bytes, a kind 12 bytes and an operation 40 bytes before owned payloads. Request, graph edge lists and observation strings are borrowed. Stack initialization and copies can be optimised, so these are storage extents, not measured memory traffic. Post-batch process RSS ranged from 4,349,952 to 4,399,104 bytes. No heap hook or per-call tracing perturbed the measurements.

## Physical energy and uncertainty

| Extra negations | Direct reused | Modular reused | Direct fresh | Modular fresh |
|---|---:|---:|---:|---:|
| 0 | 0.837 | 0.919 | 2.095 | 2.267 |
| 4 | 0.931 | 1.128 | 2.632 | 2.938 |
| 16 | 0.871 | 1.430 | 5.219 | 5.717 |

Values are median gross package microjoules per correct successful task, including correct unknowns. The planning-only CSV rows instead count validated plans. Windows Energy Meter RAPL_Package0_PKG raw differences in picowatt-hours are multiplied by 3.6e-9 J. The meter brackets the go message through receipt of the batch summary, including background work, IPC and meter perturbation. Median outer/worker wall ratios were 1.001 to 1.008. No idle subtraction or process attribution. Counter update lag, power state, cache reuse and shared machine activity limit energy conclusions. Paired sign intervals assume independent continuous blocks and have nominal 96.1% marginal coverage. Block order was shuffled, with no trimming, affinity pinning or simultaneous confidence guarantee.

## Next experiment

For A2, freeze one set of source-scoped M4 panel observations and manually labelled expected predicates. Share the exact same OCR readings and geometry across a fixed pipeline, typed composition and a losslessly specified text round trip. Separate extraction from interpretation. Include stale IDs, wrong units, low confidence, crop transforms, touching boundaries, partial readings and contradictory evidence. Preserve unknowns and refusals in all arms. Never interpret OCR confidence as a numeric interval. Declare conservative outward rounding for any move to integer bounds. Reject unsupported polygon or frame conversions.

Compare fresh planning with a shape-only reusable template that rechecks values, source identity and transforms on every binding. Keep mandatory validation inside measurement and report encoding, allocations and copy volume separately. Require identical protected outcomes before comparing speed. A1 cannot safely reuse its plans across images because each plan owns a borrow of one request. That restriction is the main architectural question for A2.

## Reproduction and verification

Intel Core Ultra 9 275HX, Windows 11 build 26300, rustc 1.100.1 release, local M4 Python 3.12.16 environment. No camera or model inference. Twelve serial blocks with 4096 warm calls and three million timed items per cell. The controller reuses the E1 package meter and M3 checkpoint lock, records worker and source digests and rejects incompatible blocks. Use a fresh run number on a different build or machine. Repeating a number resumes the same run.

~~~powershell
cargo build --release
target/m4-env/Scripts/python.exe experiments/a1.py 2
python experiments/a1_review.py target/experiments/a1/2/records.json
~~~

Run 1 replay matched SHA256 3ffa0914e861fa49a77cc37617e23ca4b45249ae5ddf67dac3fc6f77ea91a1be. Raw blocks stay in ignored target. The CSV holds median ns, reciprocal throughput, median gross joules/item, maximum RSS bytes, median outer ratio and paired savings relative to the corresponding fresh arm. The separate reducer checks coverage, sizes, bounds and raw counter progress.

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (91), cargo build --release, uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments (46), and target/m4-env/Scripts/python.exe -m unittest discover -s perception (8). All passed. Ran the release A1 commands in the guide including both negative cases. Also ran target/release/ami list, plan and run on fixtures/converted.json, run on fixtures/frame-mismatch.json and fixtures/time-mismatch.json (expected failures), and bench --iterations 100000. M1 preconstructed inline, reused and replanned medians were 6.85, 81.79 and 94.74 ns. M1 uses a different task and is a regression check only.
