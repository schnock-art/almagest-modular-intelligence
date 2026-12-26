# A1.1 | How much does repertoire growth cost?

**Keep the flat catalogue and reuse checked plans for stable inputs. Proceed to E4.** Enumeration became meaningfully more expensive. Execution of an already checked A1 task stayed close to its original cost across catalogue sizes within the same build. Tiny computations still favour specialised code. These results demonstrate access to manually authored functionality. No autonomous selection, learning or acquisition was tested.

[Registration](a11-protocol.md) at cdfe74f, [agent guide](a11.md), [architecture](architecture.md), [primary measurements](a11-measurements.csv) at e3f6868 and [corrected-build replication](a11-replication.csv) at 121da35. The starting revision was the completed A2 branch 5daee14.

## What is counted

| Family | Additional IDs | Tested scope |
|---|---:|---|
| Logic | 7 | Kleene implication and equivalence, quantification, finite polynomial constraints and consistency |
| Algebra | 10 | Exact rational operations, singleton conversion, canonical polynomials, substitution, arithmetic and linear/quadratic real roots |
| Linear algebra | 18 | Dense vectors, transformations, projection, matrix operations, linear solve, QR and symmetric eigensystems |
| Geometry | 8 | A1 coordinate conversion, 2D rotations and frame changes, polygons, segments, 2D lines and 3D planes |
| Graphs | 8 | Weighted paths, cost extraction, directed/undirected components and cycles, topological order, spanning tree, matching and flow |
| Probability and uncertainty | 9 | Enclosures, discrete moments, conditional and posterior probabilities, evidence combination and scalar decision |
| Statistics | 7 | Sample summaries, covariance, correlation, least squares and Student t interval |
| Calculus and optimisation | 4 | Polynomial derivative, exact integral, numerical quadrature and bounded minimisation |
| Time | 5 | Interval relationships, signed change, adjacent transitions and endpoint rate |

There are 76 additions and 22 original entries. Four additions are explicit adapters or projections (singleton, coordinates, cost and probability). Weighted cycle detection overlaps A1 conceptually but consumes a different graph representation. The other 71 are computational or predicate entries. This is a count of callable contracts, not independent algorithms. No synthetic padding to 100 or 200. The input and invocation syntax add no operations to the count. The original 22 include constructors. The coverage panel is purposive and does not estimate a population distribution.

## Dependency decisions

Cargo metadata, local sources and release histories were inspected. All selected versions built together with rustc 1.100.1 on Windows x64. The lockfile grew from 12 to 68 packages, including target-specific and optional packages. Two hashbrown versions remain through petgraph and indexmap. No dedicated GPU, model, network call at execution or external numerical service is required.

| Pinned crate | Declared licence | Fit and limits |
|---|---|---|
| [nalgebra 0.35.0](https://docs.rs/crate/nalgebra/0.35.0) | Apache-2.0 | Dynamic dense algebra, borrowed slice views and decompositions. Use std without macros. Avoid a second ndarray interface. |
| [num-rational 0.4.2](https://docs.rs/crate/num-rational/0.4.2) | MIT or Apache-2.0 | BigRational intermediates. Older 2024 release. Bound degree and narrow results explicitly. |
| [petgraph 0.8.3](https://docs.rs/crate/petgraph/0.8.3) | MIT or Apache-2.0 | std graph kernels without extra graph representations. Map local node IDs and preserve directedness. |
| [geo 0.34.0](https://docs.rs/crate/geo/0.34.0) | MIT or Apache-2.0 | Planar validation and predicates. Disable default triangulation and multithreading. No general spatial reference conversion. |
| [statrs 0.19.1](https://docs.rs/crate/statrs/0.19.1) | MIT | Sample statistics and Student t quantile. std only, no random sampling. |
| [gauss-quad 0.3.2](https://docs.rs/crate/gauss-quad/0.3.2) | MIT or Apache-2.0 | Fixed nodes with the same nalgebra release. One additional locked package. No adaptive integration budget. |

The register of direct dependencies is not a transitive licence or security audit. Changelogs show releases in 2025 for petgraph and 2026 for geo and statrs. Release age and successful compilation are weak maintenance signals. Revalidate the older rational and smaller quadrature dependencies on upgrades. The crates are statically linked through the Rust package. Only this host was tested. Pinning reduces variability, but floating-point results and decomposition bases can change between backends. microlp 0.9 was considered for general linear programming. An enforceable solver work bound and a typed feasibility/certificate contract were outside this reference run. LP, general symbolic rewriting, automatic differentiation over arbitrary graphs, unrestricted nonlinear optimisation, arbitrary units and full 3D solid geometry remain deferred. Exact differentiation already covers the bounded polynomial language.

## Correctness and architecture

The original immutable plan is still the execution authority. New mathematical objects pass through the same ordered steps. The catalogue rejects absent capabilities. It does not resolve goals. A2's changing inputs revalidate against one checked template. A1.1 vector reuse instead borrows one unchanged input, so it cannot claim an advantage on arbitrary changing arrays.

H1 was not an unconditional pass. Initial positive, boundary and protected tests passed. Two subsequent numerical probes found incorrect collapse to zero. A norm of 1e-200 underflowed when squaring, and the product of two probabilities of 1e-200 was reported as zero. The corrected norm and distance fold use hypot. Probability products and normalisation now abstain on detected collapse to an endpoint with positive competing mass. Added regressions pass. This does not make binary64 interval-certified. Exact contracts do not silently approximate on overflow.

The suite checks every new ID, including exact examples, analytic substitutions, QR reconstruction and orthogonality, eigen residuals, a generated dot/product/root grid, all 64 directed three-node arc subsets against enumerated minimum cuts, singular and ill-conditioned matrices, invalid geometry, unit and frame disagreement, empty domains, absent evidence, duplicate sources, size limits and malformed data. Two A2 readings on either side of a threshold and one ambiguous reading were rebound and compared. The separate frozen A2 audit still agreed across all 162 task cases. These are same-author tests and independent mathematical references. There was no independent laboratory replication.

H2 passed on the specified tasks. The 22-entry prefix admitted the A1 instrument example. At 40 it added finite constraint solving. At 60 it also admitted the linear system. Full coverage was 9/9 including spatial clearance, route tariff, Bayesian decision, symbolic integration, interval anomaly and the A2 panel. Unsupported tasks abstained at smaller levels. The different-frame and repeated-source controls never produced an answer. There were zero observed incorrect ID selections or protected mismatches. Unknown was required in the original instrument and anomaly cases. The CLI trace shows exactly which step references were authored by hand. A registry hit is not an independently discovered composition.

## Repertoire scaling

Twelve paired blocks per build. Primary median wall ns per item, except for bytes, candidate count and coverage.

| Entries | Reserved bytes | Build | Name lookup | Typed scan | Candidates | Plan | Execute | Template | Rebind + execute | Coverage |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 22 | 1936 | 57.3 | 9.5 | 5.4 | 0 | 94.5 | 51.0 | 520 | 894 | 1/9 |
| 40 | 3520 | 174 | 13.2 | 42.3 | 1 | 94.9 | 51.2 | 520 | 894 | 2/9 |
| 60 | 5280 | 308 | 14.0 | 91.1 | 7 | 94.5 | 51.3 | 522 | 894 | 3/9 |
| 98 | 8624 | 557 | 20.2 | 162 | 10 | 94.3 | 51.3 | 522 | 897 | 9/9 |

H3 met both gates. Paired full versus baseline lookup increased 113.6% [109.4,118.2]. Checked execution changed +0.53% [-0.43,2.55]. Replication gave +112.9% [108.6,117.7] and +0.08% [-0.06,1.02]. Checks on alternating compatible and wrong-frame A1 requests stayed near 26 ns. Full planning of the same seven-step A1 task includes availability checks. The named A1 operations are at the front of every prefix. This controls task complexity and favours early hits. It does not imply that planning using late entries is constant. The experiment compares prefixes in one extended executable. It cannot measure the effect of adding code to the old A1 executable.

Lookup cycles two early hits (above, distance) and one miss. The candidate scan considers new math operations accepting two dimensionless length-three vectors in the same frame. Its ten results include addition, subtraction, dot, cross, distance, angle, projection, covariance, correlation and regression. They are port-compatible, not semantically interchangeable. Existing A1 cannot consume those dense vectors. A plan never picks the first compatible operator. The separate A2 22-step joint task alternates two synthetic IDs and readings with true and false results. Rebinding includes evidence validation and decision creation. No OCR acquisition in this comparison.

A post-registration diagnostic using a standard HashMap found additional index construction of 287 ns at 22 and 1350 ns at 98. With 22 entries mixed lookup worsened from 9.43 to 14.10 ns. With 98 it went from 21.36 to 15.95 ns. Cycling every full-catalogue ID went from 29.01 to 16.62 ns. Estimated additional construction payback at full size is roughly 250 mixed or 109 evenly spread queries, ignoring extra memory. This optional 12-round rotating-order probe is not a decision gate. Name indexing does not answer a typed enumeration request. Retain linear lookup for now. Revisit signature indexing only where profiles show actual repeated candidate search.

## Cost of a numerical composition

The five-step numerical program checks whether the dot product of two equal-width vectors exceeds zero. Inputs are ones and twos. Handwritten and fresh paths validate values and space and consume the product and predicate. The direct nalgebra kernel checks the product only. It is a lower reference. Reuse amortises admission, scans and outer allocation over identical immutable requests. It validates neither new vectors nor a moving evidence stream. Use the handwritten comparison for economic conclusions. No kernel speedup is claimed.

| Width | Kernel ns | Handwritten ns | Validate ns | Fresh ns | Reuse ns | Convert ns |
|---:|---:|---:|---:|---:|---:|---:|
| 3 | 1.84 | 19.46 | 45.72 | 204.77 | 94.13 | 174.96 |
| 1024 | 71.64 | 790.29 | 745.68 | 983.07 | 162.08 | 308.79 |

H4 passed. Paired reuse saved 110.69 ns or 54.06% [53.66,54.32] at width three and 821.46 ns or 83.50% [83.44,84.56] at 1024. Replication saved 53.37% and 83.35%. Compared with handwritten, fresh added 185 ns (+953%) and 193 ns (+24.6%). Reused small composition still cost about 4.8 times the handwritten path. The large reuse advantage mostly reflects avoiding immutable input rescans. Handwritten code with identical prevalidation could also omit those scans. Reused throughput reached 10.62 and 6.17 million tasks/s. Validation is preflight alone. Conversion copies two slices into an owned request and destroys it. Separate stages are not additive.

An isolated counting allocator measured 100 consecutive iterations per cell. Registry creation used one allocation proportional to size. Static strings, executable code and allocator overhead are excluded from reserved bytes. Maximum sampled worker RSS was 5,976,064 bytes in the primary run. The original fixed plan and its execution requested no allocations. Template construction requested seven allocations/1279 bytes and joint rebind 18/537. Fresh numerical execution requested one allocation/224 bytes. Reuse requested that allocation once per diagnostic batch. Conversion requested eight allocations/384 or 16720 bytes, including 48 or 16384 bytes of mathematical input payload. The kernel uses borrowed views. These are logical payloads and allocator requests, not measured memory-bus traffic.

### Gross energy

Primary measured package microjoules per successful decision, including background and control activity.

| Width | Handwritten | Fresh | Reuse |
|---:|---:|---:|---:|
| 3 | 0.468 | 5.51 | 2.48 |
| 1024 | 17.29 | 25.87 | 3.92 |

For the full catalogue, A1 execution measured 1.29 microjoules per correct unknown and A2 rebind 25.68 per correct decision. Windows RAPL_Package0_PKG differences in picowatt-hours were multiplied by 3.6e-9. No process attribution or idle subtraction. The three-element kernel reached the four-million-call cap in about 7 ms. One such window returned equal endpoints. The controller rejected the incomplete block and resumed from nine valid checkpoints. Treat the kernel's short-window energy as unresolved even though subsequent raw endpoints advanced. The baseline typed scan also had short windows near 22 ms. Corrected-build power varied, for example fresh width 1024 fell to 20.45 microjoules. Do not infer whole-machine savings or causal power from latency.

## Reproduction and verification

Intel Core Ultra 9 275HX, Windows 11 build 26300, rustc 1.100.1 release. Use the [M4 Python environment](m4.md) for the E1 meter and psutil. The warm stage counts were selected after a pilot. Each cell warms 256 calls. For each block, Python Random(64100+b) shuffles 44 cells. The controller excludes IPC from Rust wall time and surrounds go through result with the independent package meter. Raw endpoints and checkpoints stay under ignored target. The separate reducer checks coverage, counter direction, bounds and denominators. CSV comparisons use paired medians and sorted ranks 3 and 10. These intervals have nominal 96.1% marginal sign coverage under independent continuous blocks. No familywise inference. Hot-cache repetition, scheduler state, compiler optimisation and shared machine activity limit generalisation.

~~~powershell
cargo build --release
target/release/ami a11 experiment run 3
target/release/ami a11 experiment replay 3
target/release/a11-bench coverage
target/release/a11-index
~~~

Use a new integer per build or configuration. Run with the same number resumes matching checkpoints. Replay reduces existing raw blocks without remeasuring. AMI_PYTHON can override the local interpreter. A fresh checkout can repeat the procedure but cannot recover local raw blocks from summary tables. In the CSV width zero identifies the fixed catalogue study. Percent changes use 22 as reference there, handwritten for vector cells except reuse against fresh. Negative means faster. Non-task rows give cost per call, including correct abstentions where expected.

Run 1 SHA256 01c4db8f6a278aa56dae0ae4219b6661b18bdc91a0f2877199c17763f3f5a393. Run 2 SHA256 ed48ad037e806c38487a29e66f33adb19425fb7480327dd9db0b6c119c4cf2a2. Replayed the primary summary and reproduced the replication hash from checkpoints.

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (102), cargo build --release, uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments (50), target/m4-env/Scripts/python.exe -m unittest discover -s perception (8) and experiments/a2_audit.py 1 under the M4 interpreter. Ran release ami list, plan and run on fixtures/converted.json, run on fixtures/frame-mismatch.json and fixtures/time-mismatch.json with expected refusals, and bench --iterations 100000. Preconstructed M1 inline/reused/replanned medians were 6.63/76.14/82.23 ns. No long historical study was retrained or rerun.

## Next decision

E4 should test end-to-end costs and blind bottleneck identification before choosing where to optimise or reacquire evidence. Keep the expected dominant component hidden from the selection process. Then use A3 to test held-out transfer, with identical protected observations and misleadingly compatible alternatives. Autonomous gap detection and acquisition require an independent way to distinguish missing capabilities from bad inputs, poor evidence and an invalid route. None of those policies is enabled by A1.1.
