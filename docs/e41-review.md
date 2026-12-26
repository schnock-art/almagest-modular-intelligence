# E4.1 | When is an investigation worth paying for?

**Keep simple timing and selective trials as controls for A3.** Updating a short profile helped forecast service cost. Automatically buying another paired trial on evidence of drift did not establish a general economic benefit. In particular, baseline latency gives no direct information about a change affecting only the alternative. Keep all E4.1 mechanisms opt-in.

[Registration](e41-protocol.md) at 136b404 on E4 02ecd46. [Frozen policies](../experiments/e41_online.py) at 3677fc6. [Measured and replayed aggregates](e41-measurements.json) include the actual intervals, physical cells and decision costs. Local raw digest 0ecbfc5ff21198fccb045da0bd18d7d7ac9917ac3d089b67302756293f09c113. No E4 records were replaced.

## Design and audit

Development averaged 28 ms per ordinary queue and 43 ms per two-look scene. The pilot used separate seeds, plus a one-request compatibility smoke for each path. Nine independent calibration displays priced a second observation at 11.1813 ms. The release campaign took 85.9 s on this workstation. Checkpointed all recipes, episode groups, physical windows, overlap and lifetimes. Replay rechecked records against their checksums. A separate [audit](../experiments/audit_e41.py) recomputed removal rankings, truth from display values, provenance relationships, trial eligibility and complete expenditures. This was a separate program by the same author. No external reviewer.

There were 520 draws from 26 new queue recipes built from familiar E4 primitives. Six near-equal targets per recipe. The last two recipes share a fixed synthetic instrument with varying other requests. Rounding there yielded 512 distinct descriptors, some of whose fields do not affect every operation. All draws retained per protocol. Removing eight repeats left 273/274 correct calls on 303 resolved descriptors. Held-out generalisation means unfamiliar combinations, counts and sizes. It excludes unseen hardware, new algorithm domains and physical sensor sessions.

Confidence intervals resample whole groups 4000 times, retaining both blocks, paired policies and dependent epochs. Primary intervals use 98.75% each, others 95%. There are 26 queue and 40 scene clusters. With shared primitives, one host and few clusters, intervals describe sensitivity to recipe mix. No inference to all applications. No learning or production deployment.

## A. Blind localisation

Three shuffled-key traces fed the frozen E4 decision rule. Two independently shuffled complete and omitted executions supplied marginal wall effects. Omission controls are never eligible for use. The top reference required 45% and a 15 point lead. These conditions resolved 308 draws. AMI called 278 and got 277 right, **99.64% [98.45,100]** conditional accuracy, coverage 90.26% [87.29,93.36]. It called 23/212 unresolved queues (10.85%). H1 passed. The full output had 301 calls and 219 abstentions.

On all 308 resolved draws random got 34.7%, last exclusive 98.7%, median unit cost times frequency 99.0%, first-value cache 98.4% and Amdahl ordering 99.0%. Selective accuracy has a different denominator. Counting abstentions as misses gives 89.9% for the selective rule. A simple baseline is sufficient when a forced rank is needed. Across all queues mean reciprocal rank was 0.933 and the stability score's Brier loss 0.091. The only resolved miscall was queue 413. Three traces favoured template setup but omission favoured execution. Two noisy blocks are fallible evidence. The ideal half-cost opportunity forgone from wrong calls averaged 0.048 percentage points across all draws, excluding abstention cost. This is a bound under separable work.

Median selection cost 37.8 microseconds. Trace wall versus uninstrumented mean had median -0.55%, too noisy to establish a saving. Five two-worker probes produced a median summed child/parent elapsed ratio of 1.76. Never apply serial removal shares to those overlapping spans.

## B. Validity under drift

Ten paired conditions per recipe yielded 260 replayed lifetimes, 24 epochs each, including 26 stable and 234 changed. Across the 260 endpoint pairs 164 changed top removal rank. Endpoint rank can stay fixed while costs change. The hidden schedules mix measured request rates, sizes and implementations with synthetic interpolation, multiplicative noise, recurrence, periodic, temporary, abrupt and gradual transitions. Two abrupt schedule codes use the same shape. Resource availability is represented by scaling wall costs, without actual processor throttling. The generator is not a physical drift trace.

| Profile | Mean absolute fractional error | p95 | Refreshes | Missed first changes / 234 | Stable refresh rate |
|---|---:|---:|---:|---:|---:|
| Frozen | 32.62% | 81.56% | 0 | 234 | 0% |
| Every sixth | 16.34% | 71.04% | 1040 | 70 | 16.67% |
| Rolling three | 13.01% | 61.53% | 6240 | 0 | 100% |
| EWMA | 13.45% | 56.75% | 6240 | 0 | 100% |
| Residual | 14.05% | 64.38% | 712 | 48 | 0.96% |
| Two-sided CUSUM | 13.87% | 69.15% | 640 | 51 | 1.92% |
| Bounded adaptive | 11.78% | 61.30% | 558 | 41 | 1.60% |

H2 passed. Paired improvement over frozen was **20.84 points [17.18,25.29]**. The adaptive rule used 11.4 microseconds per lifetime, with 96 pre-change or stable refreshes. Mean delay 0.39 epochs among detections within four observations. Unconditional updates count as refreshes irrespective of evidence. Detection is about service cost, not cause or bottleneck identity. All 26 alternative-only improvements went undetected. Worst individual adaptive error reached 496%. Low average error does not justify unconditional confidence.

## C and E. What to change, and when to test

The opportunity set is narrower than the suggested 30-50 independent variants. We tested 26 recipe-specific applications, including reverse changes, plan and buffer reuse, validated specialisation, cached immutable JSON, joined RPC batches, persistent fixed versus modular visual processing, no-op and dropped work. The fixed route does not remove OCR. Fresh process startup versus persistence remains in E4. No new solver or fictitious variants to fill a quota. Contracts cover the synthetic fixture domain. Every dropped queue is ineligible.

Of 494 non-dropped pairs the median absolute saving forecast error between blocks was 11.59 points, p95 65.50 and worst 124.56. The 150 pairs saving at least 5% twice had median absolute break-even error of 3 jobs and worst 40. This subset excludes failed and non-paying pairs. One-shot transfer of a small benchmark is risky.

The investigation rules receive a noisy reuse forecast, uncertainty, a finite trial budget and chosen-route outcomes. A paid probe buys both block-one costs. The corresponding block-two costs determine service performance. Future outcomes, schedule and oracle never enter a decision. Validity is mandatory even on an old recommendation. A residual over 25% triggers reconsideration in the conditional rules. The information heuristic discounts an initial 12% prior saving for uncertainty and drift, comparing it to an estimated two-job expense plus margin. This is an authored approximation, not a learned posterior or optimal value function. Forecasts are fixed per lifetime. A trial may decide against a change. Every attempt is charged.

| Strategy | Trials | Rejected | Trial s | Rejected s | Total s | Mean saving vs never |
|---|---:|---:|---:|---:|---:|---:|
| Never | 0 | 0 | 0 | 0 | 248.65 | 0% |
| Once | 260 | 131 | 2.33 | 1.31 | 247.87 | 4.71% |
| Always within budget | 2278 | 1186 | 27.07 | 18.70 | 266.68 | -24.45% |
| Periodic | 758 | 385 | 8.20 | 5.08 | 246.06 | -1.90% |
| Payback threshold | 691 | 385 | 9.52 | 6.11 | 247.86 | -0.76% |
| Expected benefit | 592 | 341 | 8.57 | 5.57 | 247.00 | 0.03% |
| Information heuristic | 506 | 293 | 7.99 | 5.15 | 247.04 | 0.99% |

Totals are replay seconds including measured Python rule time, logging and state updates. Service observations are assumed available at job boundaries. Additional telemetry infrastructure, shared experimental preparation and engineering time are excluded. A rejected trial need not be a bad decision. Rejected seconds means spending on rejected trials, excluding losses from accepted poor changes. Mean saving weights lifetimes equally, total time weights expensive lifetimes. H3 inconclusive at **0.99% [-3.27,5.91]** despite 1.61 s aggregate gain. Only 101/260 improved. Fifth percentile -31.42%, worst -90.22%. The heuristic disagreed with a 5% hindsight action threshold on 2391/6240 epochs. Mean regret against free perfect per-epoch selection was 12.79% of baseline. Never had the lowest measured cost among seven rules in 125 lifetimes, including near ties affected by Python timing.

Exploratory sensitivity charged a trial after each profile refresh, observing only the active service and acting from the next epoch. Initial testing alone gained about 4.5% on average. Bounded adaptive made 577 trials and lost about 0.66% on average despite aggregate cost near 245.57 s. A profile update and an intervention investigation should have different triggers.

## D. Perception and reacquisition

1040 synthetic episodes, shared readings for each policy. Controlled fonts, layout, lighting, perspective, blur, noise, occlusion and variable digits. The second independent look uses a clean layout. An explicit change flag and a noisy prior are available, correlation comes from source identity. A conflicting reading can force abstention. Duplicate sources cannot vote. Heterogeneous A2 errors map to unknown for policy scoring. Full A2 checks stay active. Inference is against the latest true display. Priors and change flags are authored signals that would need real acquisition in practice.

| Policy | Correct | Wrong | Abstain | Looks | Replay ms/episode | Live J/correct |
|---|---:|---:|---:|---:|---:|---:|
| Single | 429 | 280 | 331 | 1040 | 19.70 | 1.29 |
| Always | 613 | 142 | 285 | 2080 | 36.38 | 1.40 |
| Confidence | 613 | 202 | 225 | 1821 | 32.38 | 0.97 |
| Consistency | 662 | 164 | 214 | 1713 | 30.61 | 1.07 |
| Redundancy-aware | 629 | 148 | 263 | 1739 | 30.20 | 0.90 |
| Priced | 557 | 196 | 287 | 1483 | 26.34 | 1.23 |

The cap blocked 256 otherwise eligible second looks. Priced saved **0.574 [0.534,0.614]** observations versus always, but lost 5.38 points correct [2.40,8.46] and added 5.19 points wrong [2.69,7.60]. H4 failed its quality gates. Redundancy-aware avoided 132 wrong answers relative to single per 699 additional looks (0.189 each), versus 138/1040 for always. It bought fewer looks and preserved similar quality. Formal equivalence was not tested.

First observations on 655 truthful initial displays (stable, duplicate, later conflict) yielded 57 wrong including 15 confident errors at confidence >=80 costing 0.259 s of acquisition and processing. Another 146 errors including 49 confident came from 251 deliberately misleading initial displays. A further 77 wrong against current truth arose in 134 transitions. Temporal staleness and injected errors are not OCR failure rates. In 418 stable episodes, 148 independent second readings changed the returned outcome, including changes to or from unknown. Duplicate replays added no information. This challenge mix cannot estimate field prevalence.

## Physical scope

Intel Core Ultra 9 275HX, 24 cores / threads, about 31.4 GiB visible, Windows 11 build 26300 Balanced, Rust 1.100.1 release, binary64 and checked rational kernels, Python 3.12 and pinned M4 CPU English OCR. Temperature, AC state and throttling unobserved. Gross package energy via E1 with 3.6e-9 J/pWh. No idle subtraction, GPU or whole-system claims. Each arm received one >=100 ms window for condition 12 of each recipe and a separate live run on 40 matched scene-3 episodes per look policy. All 58 counters advanced. Live outcomes matched replay. Correct denominators in policy order were 15, 27, 26, 28, 27 and 23. These small energy samples are descriptive. Never infer energy from latency.

Physical arrays in the JSON give wall ms, Python plus worker CPU ms and package J per complete queue. Recipe 0 fresh to hand fell from 4.12 to 2.04 ms and 0.157 to 0.075 J. Recipe 18 representation reuse fell from 1.61 to 0.41 ms and 0.0245 to 0.0099 J. Six pairs had opposing energy and latency changes. Recipe 3 improved wall from 6.72 to 5.56 ms but energy rose from 0.168 to 0.185 J. Recipe 13 went from 4.64 to 5.40 ms and 0.139 to 0.124 J. No claim of stable tradeoffs without replication. Peak working sets about 98.0 and 5.5 MB, excluding idle vision core. Separate allocation probes over 100 dense width-1024 operations measured fresh 100 allocations / 22400 bytes vs reused one / 224 bytes. Conversion allocated 1672000 bytes including 1638400 payload bytes. No full Python allocation tracing.

## Reproduce and inspect

Provision [M4](m4.md) on Windows with the E1 meter. Use an unused run number for changed builds. Identical commands resume matching parts under target/experiments/e41. Review and audit need local checkpoints. Only aggregates belong in Git.

~~~powershell
cargo build --release
target/release/ami e41 pilot
target/release/ami e41 run 2
target/release/ami e41 review 2
target/m4-env/Scripts/python.exe experiments/audit_e41.py 2
target/release/ami e41 inspect 2 0
target/release/ami e41 invest 2 4
~~~

Run 1 examples on this host use inspect 1 0 for an abstention and paired prediction history, inspect 1 413 for the miscall (indices 260-519 inspect standalone queues). Invest 1 0 rejected a trial, 2 deferred, 4 saved 18.14 ms and 17 lost 97.19 ms. Actions show forecast gain in jobs, evidence reuse, active alternative and drift. Replay costs use ns. These commands never deploy changes.

Ran the commands above with run 1, cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (102), cargo build --release, target/m4-env/Scripts/python.exe -m unittest discover -s perception (8), experiments/a2_audit.py 1 under that interpreter (162), uv run --isolated --no-project --python 3.12 --with numpy==2.3.5 python -m unittest discover -s experiments (60 after deferring optional OCR imports). Release ami list, plan and run fixtures/converted.json, expected frame-mismatch and time-mismatch refusals, bench --iterations 100000 (13.45/57.66/77.86 ns preconstructed inline/reused/replanned), e4 invest 2. No full historical or E4.2 reruns.

## Next decision

Carry simple baselines, negative-transfer controls and paid investigation into A3. Require a fresh economic case before introducing a permanent adaptive controller. Reserve the [hardware comparison](e42-design.md) for a separately registered campaign.
