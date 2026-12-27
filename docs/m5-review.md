# M5 + R3 | When does remembering pay?

**Keep direct execution and simple bounded caching available.** A dimension gate preserved room for expensive factors. On changing demand our adaptive eviction policy failed its test. Refreshing at high demand reduced missed savings but did not establish an acceptable total cost. Nothing was promoted.

## Reproduction and scope

[Registration](m5-protocol.md) at 9ae2f14, after two pilots on seed 99001. [Paired aggregates and audit](m5-measurements.json), [follow-up design](m5-supplement.md) at 4d74875 and [controls](m5-controls.json). Run 1 on Intel Core Ultra 9 275HX, Windows 11 build 26300, balanced power, 31.4 GiB, Rust 1.100.1 release and M4 Python 3.12. Serial elapsed 40.03 s for 4,938,309 checkpoint bytes. Manifest digest c26edb8abe692d0cf9998cbc33bc48771943fbd3d651d7eb5237d430213ab699. No private states or manifests in Git.

Use the [M4 environment](m4.md) or AMI_PYTHON. The optional learned control reads the local M3.1 identity fixed continuous Cartesian paired ReLU model seed 11. The separate geometry control needs the pinned B1 DocLayNet cache. Run 1 is closed. Its local review uses the saved evidence. After adding tests the executable digest changed. Never mix builds on resume. Use an unused number for a new measurement.

```powershell
cargo build --release
target/release/ami m5 pilot
target/release/ami m5 run 2
target/m4-env/Scripts/python.exe experiments/m5_audit.py 2
target/release/ami m5 review 2
target/release/ami m5 trace 2 stable 7
target/release/ami m5 compare 2 mixed
target/release/ami m5 history 2 shift 224
```

Replay the frozen supplementary panel with the M4 interpreter running experiments/m5_supplement.py N only as a replication. Trace is historical. It exposes dependency, state representation, gate, age evidence, admission, displaced keys and clocks. Stable is LRU, mixed is threshold, drift is adaptive. Compare also accepts cheap and small. History index is 56 times environment number plus 8 times mode number plus A3 group index. In [generator order](../experiments/m5_history.py), shift 224 and 225 compare natural spatial and relational, with --block 0 through 5. Main blocks 0 through 23.

## Four decisions

Each contrast is a mean over 24 paired generated blocks. Joint whole-block bootstrap, 10000 draws, two-sided 98.75% intervals. No independence assumed for requests within block. These describe a single machine and task grammar. Timings may covary with host load. Seeds were held out, mechanism families were shared with development.

|Test|Mean in percentage points|Interval|Required|Decision|
|---|---:|---:|---:|---|
|H1 validated LRU vs fresh, stable|67.04|59.81 to 71.79|>20|Supported|
|H2 threshold vs faster of fresh and unconditional LRU, mixed|51.32|45.71 to 57.00|>5|Supported|
|H3 adaptive vs fastest conventional cache, changing|-11.49|-23.40 to -1.26|>5|Rejected|
|H4 smaller slack across opportunity and cost gates|1.18|-0.074 to 2.39|>0|Inconclusive|

Savings are paired ratios. Selecting the fastest control in hindsight is a deliberately demanding comparator and can favour noisy controls. H4 is a joint margin, not a direct saving. The independent audit reconstructed all four means from checkpoint parts. It shares the generators, checks block integrity, separately bills 46,080 decisions and checks each output vector on three diagnostic paths (38,304 vectors, maximum absolute error 1.34e-15 rounded up against NumPy inverse multiplication). Other timing paths check every residual plus a first-coordinate aggregate against fresh execution. All generated numerical jobs completed.

## Computational lifetimes

Each request supplies a deterministic dense symmetric positive definite matrix and a varying right-hand side. Sizes 16, 24, 40 and 56, plus single scalars. Timings include decisions, allocation, reconstruction or borrow, solve, residual, replacement, indexing and drop. Preconstructed input generation, IPC, trace serialization and external scoring are outside the kernel lifetime. The independent path skips bookkeeping. The scalar baseline shares the vector result and residual interface. A handcrafted scalar-only API could be cheaper.

Mean microseconds per complete lifetime. Parentheses give p95 across block medians. Exact totals and worst paired losses are in the aggregate cells.

|Requests|Fresh|LRU|Threshold|Adaptive|
|---|---:|---:|---:|---:|
|96 stable|408.8 (644.9)|125.2 (240.9)|-|-|
|1200 scalar|71.7 (135.7)|88.6 (156.4)|72.0 (94.5)|-|
|1200 mixed|357.9 (672.0)|347.6 (654.8)|146.6 (193.9)|174.7 (323.0)|
|300 drift, six slots|1207.8 (1935.7)|606.6 (924.7)|612.3 (907.7)|664.2 (962.2)|
|300 drift, three slots|1159.4 (1456.6)|988.0 (1492.2)|1007.5 (1655.5)|949.8 (1548.1)|

Stable borrowed factors averaged 1.30 microseconds per success vs 4.26 fresh. Copying cost 145.0 microseconds per lifetime. LRU admitted three and hit 93 times. The separate one-key median crossover was between one solve (fresh 2.97 vs reuse 3.83 microseconds) and two (5.82 vs 3.88). This is descriptive. Different size mixes, input contracts and validation costs can move it.

Threshold queries only dimensions >=8. Mixed cost was 122 ns per success vs 298 fresh. LRU had more hits (143 vs 67), yet evicted 1,051 times and readmitted previously seen keys 1,006 times per lifetime. Threshold bypassed 1,130 scalar requests and evicted nothing. A fresh A3 check measured compiler 753 ns, hybrid 2492 ns and economy 752 ns per shared task. Economy uses the earlier fixed bypass. The result supports discriminating work classes. It does not isolate consultation from admission or demonstrate a learned cost model.

In separate instrumented traces an LRU hit averaged 78 ns routing, 31 lookup, 1218 transfer including solve and residual. Pricing every subsequent hit at the first measured construction per key projects 459 microseconds spared vs 284 observed net. This noisy projection exceeds even mean fresh time. Clock perturbation, warm-up and bookkeeping make it unsuitable for admission. Diagnostic rows store count then mean ns for route, lookup, validation including reused solve, construction, fresh solve including check, maintenance. Individual zeros can reflect clock resolution.

### Forgetting and obsolescence

Payload ceilings exclude 112 bytes per reserved entry and a fixed 1536-byte history array, allocator overhead, current inputs, temporary factors and result vectors. Peak retained payload averaged 33,408 bytes stable. Keys identify immutable coefficient families. Drift revises one requested key with probability .08 and returns to the first demand neighbourhood in quarter four. Stale entries remain inert until consulted or displaced. Refreshing a changed key also counts as reacquisition. The 384 invalidations on the adaptive six-slot diagnostic path took 100 ns on average to detect and drop after lookup, then 3882 ns to rebuild before solving. No silent revision reuse.

Against fixed LRU alone adaptive saved -12.59% at six slots and +1.47% at three. It averaged 69 and 119 readmissions respectively. Cubic-work ranking averaged 602 and 866 microseconds. Work density averaged 783 and 1025 despite few evictions. Protecting historically useful entries can obstruct fresh work. With three slots adaptive lost up to 56% vs fresh. Inspect FIFO, LFU, random, expiry, frequency, copy and history arms in cells. High hit rates and few evictions are unreliable objectives. No evidence here justifies universal adaptive replacement.

## Reconsidering alternatives

Controlled R1 replay uses fresh constraints probe and service timings, scaling the alternative by explicit regime factors. Each block sums 320 decisions. These are modelled seconds of service plus probes, setup and recorded online decision wall time. No physical execution or energy claim for these totals. Post-choice feedback assignment, evaluator billing and logging are outside the decision clock.

|Rule|Mean probes|Excess service vs oracle (s)|Total (s)|
|---|---:|---:|---:|
|Independent|0|2.363|12.282|
|Indefinite until revision|9|2.139|12.287|
|Periodic|40.88|0.814|11.720|
|Demand and age|46.75|0.793|11.833|
|Longer fixed interval|32.42|1.288|11.976|
|Observed alternative drift|20.46|1.004|11.491|

The free per-step oracle cost 9.920 s including chosen setup. Periodic spent 0.986 s in probes vs 1.121 context. Context reduced silent-improvement losses from 380 to 57 ms but increased temporary-regime losses from 75 to 184 ms. Evidence triggering reacted to deterioration while active and missed hidden gains entirely. Its lower mean total is exploratory. Regime arrays give total ns, missed ns and probe count.

## Other state transfers and energy

- Directed insertion-only graph closure passed 384 independently traversed queries. At 112 vertices and 224 insertions, incremental closure took 12.0 microseconds per sequence vs 32.5 for direct traversal and 2403 for repeated closure rebuild. Packed rows take 1792 bytes. Deletion requires reconstruction. One generated sequence per size, fixed order and small bounded graphs.
- For 12 local M3.1 inputs the final four outputs agreed with full inference and a separate NumPy calculation. A 512-byte hidden vector took median 2200 ns to construct. Downstream readout cost 127 ns borrowed or 144 ns with an in-process little-endian round trip, vs 2211 ns full. Same input, same model, same output repeated. Final-output memoisation would be a stronger baseline on identical requests. This demonstrates compatible continuation only. No verified cross-model pair, language-model cache, free-response evaluation or downstream quality improvement.
- E1 gross RAPL package windows on a separate seed include controller, IPC and input preparation. Each arm ran >=180 ms. Stable fresh vs LRU wall/CPU ns per success were 4822/4591 vs 1654/1428, package 126.42 vs 51.85 microjoules. Mixed fresh, LRU and threshold were 513/521, 410/401 and 201/200 ns, package 9.50, 13.38 and 3.30 microjoules. One window per condition. Stable threshold and LRU perform equivalent admissions but measured 31.04 vs 51.85 microjoules. Package background and timing variation preclude precise attribution. Whole-machine and study-wide joules unavailable.

## Can the past keep changing the future?

Exploratory replay, six seeds with matched sequences per population. We simulate distinct support votes for 24 retained closed predicates. An endogenous encounter adds the selected procedure as evidence. A shared external assignment overrides 20% of natural choices. No capability training. Environments differ in which routes are supplied, not in measured comparative reward. At each checkpoint reconstructed A3 stores execute twelve actual shared tasks. All 80,640 probe answers agreed. These are repeated probes on 6,720 stores, not independent observations.

Spatial vs relational disagreement counts out of six under natural selection:

|Shared supply|10|100|1000|10000|
|---|---:|---:|---:|---:|
|Fixed box|6|6|5|0|
|Varied|6|6|6|6|
|Chain|6|6|5|2|
|Order|6|6|5|2|
|Alternating chain/order|6|6|5|3|

In the varied stream, all original FIFO entries were long gone at 10,000. The initial specialists still differed in all six runs and random pairs in three. Externally assigned and equal exposure converged by 100. Diversity-preserving replacement converged by 1000. Adding 15% random exploration alone left all six specialist pairs different. Reversing endogenous tie priority also retained six differences there, but reduced alternating disagreement from three to zero. A persistent trajectory can be a consequence of deterministic voting. These observations establish neither useful specialisation nor harmful economic lock-in.

Alternating natural stores at 10,000 averaged 0.798 pairwise evidence Jaccard overlap and 0.856 procedure overlap. Shared IDs encode encounter and route. Initial source IDs can coincide across populations, so early overlap describes support labels, not independently identical observations. The natural simulator took about 10.2 ms per history vs 24.7 ms with diversity retention. These include replay bookkeeping, exclude A3 checkpoint work and are descriptive. Equal exposure rotates choices even when votes differ. Probe tie priority is always canonical. Frozen memory never admits.

In shifted natural runs all 24 staged donor loads reproduced donor routes. Reverse order and restoration preserved choices. Forty-eight paired identical replays matched exactly. Online histories simulate route acquisition with equal record ceilings, variable bytes and equal exposure. No fixed CPU allowance or paid discovery. Support materialisation reconstructs examples instead of storing original arguments. This compresses away evidence quality and uncertainty. The trajectory arrays list four horizons with spatial/relational disagreement, random disagreement, evidence and procedure Jaccard, all-pair disagreement, distinct procedures, probe ns, cumulative simulation ns, exploration, removals, payload bytes and cumulative box/chain/order/witness shares.

## Fresh external control

After A3 exhausted eligible test documents, 64 unused validation documents remained after excluding the B1 development/regression names and every test name. Follow-up stratification used independent point probes around supplied rectangles. All 256 positive and 256 negative queries matched the floating-point oracle. A constant achieved 50%. No documents excluded. A separate left-edge index produced exactly the full scan's containing rectangle IDs. Per eight queries median scan took 9.7 microseconds, index construction 3.5 and indexed queries 8.3. Median A3 compiler time was 11.7 microseconds for the different designated-box task. Do not compare these tasks as identical. This corrects the class-balance problem on a new annotation task. It measures neither detection nor natural prevalence. Retire these groups.

## Next decision

Keep the explicit bypass and bounded LRU as research controls. Prioritise A4 + R4 with evidence quality and a forgetting control before treating self-selected routes as independent support. Run E4.2 separately. A small [language grounding study](language.md) could precede any claim about unseen linguistic tasks. Preserve M6 + R5 acquisition and R6 exchange boundaries.
