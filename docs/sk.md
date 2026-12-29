# Local teaching and authority | Reproduction

[Study and exhibition](sk-review.md) · [Architecture gaps](sk-gaps.md) · [Preregistration](sk-protocol.md) · [S0](architecture.md#s0--constitutional-invariants)

Use M4 Python 3.12 with NumPy 2.2.6 and OpenCV, the O1 installation of resvg-py 0.6.0 under target/o1-lib and the release Rust CLI. Measured on Windows 11, Core Ultra 9 275HX. The CLI dispatches to local Python. No changes to ask, knowledge or production admission. Use assertions. Only fixed local examples and bounded run numbers are accepted.

~~~powershell
cargo build --release
$ami = ".\target\release\ami.exe"
$py = ".\target\m4-env\Scripts\python.exe"
foreach ($op in "inspect","passport","offer","validate","rollback") { & $ami capability $op }
foreach ($op in "teach","learn","lineage","trace","gallery") { & $ami school $op }
& $ami school run 1
& $ami school review 1
& $ami school compare
& $ami school generations
& $py experiments/sk_population.py 1 run
& $ami school population 1
& $py experiments/audit_sk.py 1
& $py experiments/sk_extra.py 1
& $py experiments/sk_basis.py
& $py experiments/sk_cost.py
& $py -m unittest discover -s experiments -p test_sk.py
cargo test --test school
~~~

School run resumes 96 checksummed blocks under target/experiments/sk/1. Population acquisition is a separate longer experiment with eight complete lineage checkpoints under target/experiments/sk-pop/1. Each controller takes an exclusive lock. The audit requires both. Keep these private. Use fresh positive numbers after changes and pass the number to both studies. Compare and generations are views of run 1. Other demonstrations reconstruct the same isolated story each invocation. Gallery regenerates trusted bytes and verifies the archived panels. Do not rasterise an external SVG. Elapsed costs and counter samples vary.

Run keys are 4f5fac39650ea57871b4e4058b11e4a2dd806953e09f3b9d6ae82071c0722d40 and 86eb8df8e63a8e28a6d2f5f15e4dceb8d0fa9f7421766c38f41948bfc3827165. The keys cover selected source dependencies and registration. Installed packages and transitive imports remain external. The review and supplemental scripts do not determine frozen task outcomes.

## The S1 contract

The factory assembles a baseline with an instance name, a private history value and local dependency and order conventions. Nothing retains a factory connection. Private competence here is a modular arithmetic probe. The Rust twin-bank test separately exercises real transfer::Bank and its underlying memory::Store. Assembly is local and trusted. Fork names are assigned by the harness.

The teacher offers an immutable Manifest or Passport in sk_port.py. Only signed Boolean literals and the closed A4.3 operator set are executable. A procedure reads at most three distinct slots among seven. Inspect validates structure before candidate execution. Versioned content identity covers the expression and primitive vocabulary. A second binding covers the complete offered record including revision, role order, claimed evidence and disclosure. The minimal manifest assumes local contracts. The richer form declares them. Origin, development history, expression identity and host principal have different fields. A changed contract requires a new binding. Neither digest authenticates the author.

The host owns the logical grant table. A grant names an instance, operation and binding on the current local host with fixed local destination, policy epoch, bounded call count and logical expiry. The harness designates an operator. The learner has no policy-modification operation in its grammar. Inspection, evaluation, validation, ordinary answer, teaching and restoration are distinct. A 16-case evaluation costs 16 logical calls plus any declared examples. These limits are experimental counts. Physical costs are measured separately. Validation compares every local pair and the offered examples. The controller generates disjoint checks. The port detects duplicates but cannot certify where a caller actually obtained its evidence. Local policy can deny execution even after admission.

Candidate evidence is separate from the active slot. A rejected lesson records a reason in a local audit and cannot update the slot. Subsequent requests check current context and full binding, then ask the host. Teaching also requires shareable scope and appends lineage while dropping donor examples. A rollback pops the prior slot. Restore brings a candidate back to quarantine without host grants. Suspension advances the environment revision. Audit records survive these actions within the local trial. The CLI example returns a validation and decision trace. The registered controller retains compact decisions, rejection reasons, usage totals and classroom pairs rather than every transient object.

### S0 evidence boundary

| Requirement | Exercised here | Open requirement |
|---|---|---|
| Computational sovereignty | Local operation without teacher or factory | Independent physical isolation |
| Decentralised identity | Distinct names, principals, histories and bindings | Identity verification, fork and issuer governance |
| Contextual and federated trust | Same content from known and unknown origins, local dependency and evidence decisions | Federated recognition and authenticated endorsements |
| Accountable agency | Local decision records, check failures and observed outcomes | Durable independently witnessed audit, complete attribution |
| Non-inheritance | Evaluation-only, successor, rollback and restore denial probes | External delegation controls and adversarial containment |
| Safety-preserving plasticity | Closed data vocabulary, staging, suspension and rollback | Protected process boundary and independent interruption |
| Proportional disclosure | Single procedure or selected pairs, local private history | Inference resistance and independently enforced disclosure |
| Revocable authorisation | Logical expiry, depletion, epoch and revocation checks | Reliable clock and offline revocation freshness |
| Resource accountability | Call ceilings, observed processor, wall and package windows | Host-enforced memory, time and power limits |
| Independent verification | Separate reference functions, fresh cases and replay | Independently trusted hardware, observers and validators |

These are cooperative roles in one process with a trusted harness, trusted primitive implementation, trusted state storage and local simulation of operator choices. Host and instance names are not credentials. There is no hostile-code test, authenticated remote provenance, untrusted general deserialisation, distributed exchange or real lease enforcement. S2–S6 retain their existing future scope. The gallery is separately authorised as a local experiment. No answer or teaching grant can publish it.

## Aggregate records

- [School](sk.json) reports panel counts across 96 paired tasks per fixture. School answer vectors are answered, correct, false positives and false negatives. Operational counts are correct after validation with abstention charged as failure. Identified adds the total labels first. Timing pairs give median selection and student reconstruction plus admission ns. Volume is JSON bytes for examples. Chain vectors are correct decisions, exact tables, passed validation and summed bytes, sequential then direct. F10 is first minus eighth correct totals. F12 is minimal median, rich median, median paired difference in ns and median relative difference.
- [Population](sk-pop.json) gives teacher correct decisions, rendered calls, wall and CPU ns and gross joules. Each curve row gives taught then independent totals across eight families at that nested size. Each arm reports admitted, correct, renders, wall ns, CPU ns and joules. Add teacher setup once to taught totals. Controller checkpoint I/O and shared warm grammar are excluded.
- [Exploratory alignment](sk-basis.json) keys encode missing coordinate (True means erased), pair budget and mapping method. Values count correct decisions, passed validations, passed validations with subsequent errors and exactly decoded held-out states, in order.
- [Supplement](sk-extra.json) includes port acceptance and correctness, correction counts, erroneous admissions and challenge detection, history modelling and environment comparisons. Model triples are correct, pairs, inspected labels for adaptive, corrective and random, with then without learner history. Environment rows give investigation fraction, success and Brier score, ordered baseline, stable, volatile, unrelated high-rate, periodic 5% and periodic 20%.
- [Timing](sk-cost.json) uses four interleaved windows of four distinct tasks. Rows contain route, jobs, correct decisions, perfect jobs, wall ns, CPU ns and gross joules. Summaries give perfect jobs per 16 distinct tasks, wall and CPU ns per job, J per attempt, per perfect job and per correct outcome. Minimal and rich use one decision per job. Ordinary routes request 32. Rejected work has no successful denominator. Null counter readings remain unavailable. Repeated jobs improve timing resolution only.

## Verification

Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (127), cargo build --release, ami list, converted plan and run, expected frame and time refusals and bench --iterations 100000 (312.93 ns reused M1 plan). Python discovery included perception (10), isolated NumPy 2.3.5 (147 with 34 optional skips) and M4 excluding test_m31* (125 including four new tests). Ruff format and F checks passed for eleven study scripts. All capability and school commands ran. Historical checks covered A1.1 replays, archived A1.2, examples and gallery, A2, R1, A3, A4 through A4.4, E4.1/2, M5, L through L3, scene and image cases, O1 through I3.2, K1, F1/F2 and F3/F4 including the corrected referee and gallery. School audit replayed deterministic decisions, filtered expressions directly for 24,576 held-out answers, checked 6,144 descendant tables and verified population records. It did not repeat the physical windows. This is an independent calculation within the same research workflow.
