# L4A | Reproduction and benchmark contract

[Exhibition and review](l4a-review.md) / [census](l4a-census.md) / [registration](l4a-protocol.md) / [visibility intervention](l4a-followup.md) / [category repair](l4a-binding.md) / [release procedure](experiment-licensing.md)

## Local CLI

Use the [M4 and O1 setup](sk.md) with assertions enabled. The Rust release binary dispatches fixed opt-in subcommands to M4 Python. Existing language interpret, ask and composition remain unchanged. In PowerShell from the repository root run

~~~powershell
cargo build --release
$ami = ".\target\release\ami.exe"
$py = ".\target\m4-env\Scripts\python.exe"
& $ami language l4a capabilities
& $ami language l4a represent
& $ami language l4a interpret "Count red flowers left of it."
& $ami language l4a alternatives
& $ami language l4a scope
& $ami language l4a paraphrase
& $ami language l4a counterfactual
& $ami language l4a diagnose "Draw three red flowers and preserve their fragrance."
& $ami language l4a gallery
~~~

The illustration scene contains five flowers. The pronoun has two candidate anchors. The supplied visibility constraint binds the second. Alternatives shows raw wording, both readings, evidence, unresolved scope, the common-answer test, chosen graph and local computation. The geometry card under scope is an authored semantic control. It compares the preferred count with a maximal positive, evenly spaced, centred row. Widths 136, 92 and 18 admit five, three and zero flowers. A count of zero is infeasible here. No generic conditional planner or causal proof is implied.

## L4A/1 longitudinal manifest

[Source specification and evaluator](../experiments/ling_world.py) at dc6ccc4 is independent of the parser. Scene seeds are offset plus zero-based block number. Every block contains one crossing of twelve intention families with fourteen expression slots. Scene, two interventions, wording, expected tuple, derived candidates and outcomes stay together in one compressed private block. The benchmark name, panel, block, family and slot identify the lineage. Author source is one AI-assisted research workflow. Target subject specifies domain. The canonical fields are operator, subject, colour, number and parameter. Evidence belongs to the block, not a global anchor ID.

|Panel|Offset|Blocks|Request slots|
|---|---:|---:|---:|
|Smoke|10|2|336|
|Development|100|8|1,344|
|Calibration|200|2|336|
|Stable|300|10|1,680|
|Fresh, now retired|1000|96|16,128|

The filter below reports one family while creating or checking each complete block. It never splits related variants into independent claims. Development and calibration substitute known variants for withheld frames. Stable and fresh use the same template bank, so stable is a regression control. New campaigns require new grammar lineages and independent contributors.

~~~powershell
& $ami language l4a panel smoke 1
& $ami language l4a panel stable 1 reference
& $ami language l4a benchmark 1
& $ami language l4a review 1
& $ami language l4a replay 1
& $py experiments/ling_extra.py
& $py experiments/ling_repair.py
& $py experiments/ling_matrix.py
& $py experiments/ling_cost.py
& $py -m unittest discover -s experiments -p test_ling.py
~~~

Benchmark starts or resumes, review reads existing records and replay recomputes every stable and fresh decision. On a new machine use a new number such as 2 consistently. Number 1 additionally compares the original aggregate including recorded clock totals. Supported numbers are 1 through 999. Signatures bind core sources and Python version. They do not authenticate a checkpoint or pin all libraries. Keep target/experiments/ling private. Primary evidence and the historical source are unchanged by the follow-ups. Separate timing scripts produce new windows, not additional independent linguistic observations.

### External comparison

With the existing registered B1 CLEVR v1.0 image-free cache, pinned local L2.1 model bank and target/l2-env run the M4 interpreter on experiments/ling_external.py. This checks the B1 archive, samples with the retirement ledger, and sends only questions by standard input to the isolated frozen translator worker. The first execution checks all model digests against prior manifests. Subsequent invocations rescore the sealed predictions under target/experiments/ling/external against the same grouped references. No automatic download, training, model distribution or new data release. The release is separate from the procedural study. See [rights](l4a-review.md#release-and-provenance).

### Blind human contributions

No contributions were used. A facilitator can display a task card without parser predictions or sample paraphrases. Obtain consent and check rights first. Give each contributor a fresh pseudonymous lowercase alphanumeric code of 6 to 20 characters. Never use a name. A single code and card can be submitted once.

~~~powershell
& $ami language l4a blind
& $ami language l4a blind collect B guest007
& $ami language l4a blind score
~~~

The example code is illustrative. Collect requires an interactive YES for local storage and evaluation. Content is private under target/experiments/ling/human. Score displays aggregate intention-card matches only. Do not show outcomes during collection or train on these submissions. Keep separate permission records. Before reporting independent fidelity, freeze an unseen batch and obtain independent annotations of supported meanings and disagreements without model predictions. The intended card alone cannot settle ambiguity or drift. An alias does not establish a unique author. Remove a withdrawn submission from future assessments. No automatic publication or onward sharing.

## Reading the records

* [Primary](l4a-results.json) forecast tuples give numerator and denominator followed where applicable by estimate and paired limits. Counts are requests except the finite catalogue. F11 lives in the cost file. Exact counts include correctly parsed cores of partial requests. Counter counts require agreement across all three worlds and a full answer. Faith requires correct binding, exact canonical tuple, independent values and full scope.
* [Costs](l4a-cost.json) paired windows are wall ns, process CPU ns and gross package J. Stable windows give requests, faithful cores without essential omissions and verified first-world results, followed by the same cost triple. Stage rows give ns per call, peak traced bytes, live Python blocks and serialised characters. [Matrix](l4a-matrix.json) probes separately identify checked operators and verified execution witnesses.
* [Reference](l4a-extra.json) and [binding](l4a-repair.json) store direct counts and paired differences. The repaired labelled adapter is used by the CLI, never retroactively by the original benchmark.

### Verification record

Windows 11, Core Ultra 9 275HX, M4 Python 3.12, NumPy 2.2.6, resvg-py 0.6.0. Ran cargo fmt --check, cargo clippy --all-targets -- -D warnings, cargo test --all-targets (127 tests), cargo build --release, ami list, converted plan and run, expected frame and time refusals and bench --iterations 100000 (79.05 ns median reused preconstructed). M4 Python ran 142 experiment tests excluding legacy test_m31* and ten perception tests. Ruff format and F checks covered the L4A files. Ran every listed research mode except interactive contribution, with blind score empty. The matrix probe initially lacked the historical relationships field. Supplying an empty relation table fixed the test fixture.

Historical checks included the supplied ask case, L1 review, L2 compare, L2.1 review 2, L2.2 and L3 reviews, l_audit, l_verify, l21_audit and l23_audit. Replayed X1 (including its 15 original control errors), X1.1, school and population, F3/F4 run 3, variation, invariant, knowledge, O1 and relevant galleries. M4 audits also covered I1/I2, environmental persistence, development and A4.2. The external aggregate matched a second scoring pass. No legacy retraining or physical capture.
