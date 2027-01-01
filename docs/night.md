# L-G4.9 · The Flower That Couldn't Be Explained

[Preregistration](night-protocol.md) · [Development lock](night-lock.md) ·
[Review](round037.md) · [Runner](../experiments/night_run.py)

## Operator

Run in Windows PowerShell at repo root. The release example is already
built on the development machine. On a fresh machine build once with
`cargo build --release --example night` before opening. Requires M4
Python, existing NumPy and the unchanged L5C Study checkpoints and freeze.
Use the same machine, environment, binary and source on Resume. Close
Codex and avoid competing loads for the physical CPU timings.

```powershell
.\scripts\night.ps1 Resume -Profile Comprehensive
```

One invocation launches or resumes 96 primary then 96 confirmation blocks.
The second panel uses separate random draws of the same design. Only the
operator opens them. Standard is a disjoint 16+16 pilot, optional and
ineligible for scoring. Smoke is two development blocks. Never concatenate
profiles. Resume starts from zero if no manifest exists. A completed
Resume verifies existing files without generating another campaign.

```powershell
.\scripts\night.ps1 Preflight -Profile Comprehensive
.\scripts\night.ps1 Status -Profile Comprehensive
.\scripts\night.ps1 Audit -Profile Comprehensive
.\scripts\night.ps1 Analyze -Profile Comprehensive
.\scripts\night.ps1 History
.\scripts\night.ps1 Gallery
Start-Process "$env:LOCALAPPDATA\Almagest\Night-1\XXXII.html"
```

Preflight checks local source, binary and weight availability, manifest
inputs and free space. Status counts files only. The first run freezes
manifest and opening before saving any blocks. Keep the entire private
Night-1 directory. One writer, one synchronous Rust worker, atomic saves,
hash per seed and final complete seal. Ctrl+C leaves earlier blocks.
Resume ignores an unfinished partial write. A missing sealed block, hash
mismatch or changed environment requires investigation. Preserve the
evidence and restore the exact original installation. Never edit seals.
Local checks detect accidents, not authenticated provenance.

Allow roughly 1–3 minutes per Comprehensive run or Audit, 15–30 MiB disk
and under 512 MiB RAM estimated from two Smoke blocks. Reserve 512 MiB
free for preflight. Soft limits checked between blocks are one hour per
invocation, 2 GiB Python peak working set and 512 MiB blocks. They do not
bound a stalled child process or include its resident memory. Audit
regenerates deterministic cases and compares them excluding timing, then
recomputes the ledger from stored observations. Analyze uses no worker
but verifies the same installation. History checks retired evidence only.
No networking or training. No forecasts on partial work.

## Reading the evidence

The complete file contains panels.primary and panels.confirmation.
Each scores entry is point, lower and upper paired percentile bounds.
Null indicates ineligibility. Evaluate gates across both panels only after
Audit. P0–11 population arrays contain summed exact episodes, wrong
decisions, abstentions, candidate checks and probes. Probes combine search
and channel operations. Tree zeros for checks mean uninstrumented.
Read by_rate, by_domain, selected_p2 and cost_ns alongside scores.
Timings are median and p95 wall ns, acquisition includes scene construction,
independent reference, JSON and Rust calls. Full and selective lifetime_ns
arrays give total, setup, validated repair and 100 reads. Warm and bare
contain whole batches of 1, 10, 100, 1000 and 10000 decisions.
Report the episode denominator, individual decision denominator,
manifest, handling of failures, service and errors together. Preserve
both confirmation misses and negative effects. Keep records private.

## Architectural census

| Existing line | Connection and remaining gap |
|---|---|
| A1/A1.1 | The resident example uses Registry::full, planning and execution for norm, weighted_cycle and overlap. Known adapters construct valid typed requests. No new catalogue entries. |
| A4.2–5 | Direct construction when correspondence is known, finite rival explanations and counterexamples, preservation of purpose and source. New Boolean learner uses these principles, without importing a frozen policy. |
| X1/X1.1 | A second channel can repair shared blindness only when it carries an additional distinction. P4 authorizes a reading. P5 denies it to every method. |
| I3/I3.1/I5 | Bounded extra probes with fixed and disagreement schedules. Supplied permission replaces any inference of permission. No learned planning or real sensor. |
| R5.1 and L4 | Keep historical evidence apart from current validation. A withheld disagreement can veto service. No retention policy or live semantic update. |
| L-G1–4 | The grammar and recursive definitions do not define classifiers on these raw types. Reuse the actual historical grid and graph materialization for regression and economics. Prefix adapts the stopping rule to two hypotheses. |
| S1/K1–3 | A local recipient decodes bounded rule indices and checks validation labels. P11 has no teacher callback. A shared column layout is supplied, with no inferred correspondence or authenticated identity. |

The botanical port takes the norm of cyclic radius differences for
equally spaced petals. A zero result tests this particular rotational
invariance. The independent check compares radii directly. Directed paths
receive optional back edges and bypasses, checked by transitive closure.
Closed intervals include endpoint contact, checked by integer set
intersection. Secondary features are disc colour, branching and duration.
The learner sees a common Boolean interface after those distinct
operations. Input generators and independent checks share authorship.
A shuffled column is an opaque local identifier only.

The new assessment stores empirical support, compatible candidates found,
evidence flag, collision witness, validation count, history size, rule
and response. Early search stops at a fit. The survivor count then gives
a lower bound, not a posterior. Refusal can reflect disputed labels,
nonidentification or a validation veto. Exact adequacy outside the finite
task is unknown. External evidence, capability invention, new word learning,
adaptive teaching and general perception remain outside this experiment.
