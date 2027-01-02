# Round 040 · The Garden We Imagined Together

[Comprehensive results](l5d-results.md) supersede the launch status below.
Both panels are sealed and retired. Use Audit or Analyze for review.

[Registration and architectural census](l5d-protocol.md) · [Development lock](l5d-lock.json)
· [Reader](../experiments/l5d.py) · [Procedural speakers](../experiments/l5d_panel.py)

## Local operation

Run in a Windows PowerShell terminal from this checkout with the existing
M4 Python and NumPy. No build, network, GPU, model, external inputs or
persistent user state. Close Codex after launching from a separate terminal.
Keep the terminal open. Use one profile for the investigation.

```powershell
.\scripts\l5d.ps1 Preflight Comprehensive
.\scripts\l5d.ps1 Comprehensive
.\scripts\l5d.ps1 Audit Comprehensive
.\scripts\l5d.ps1 Analyze Comprehensive
```

The second line also resumes. Standard substitutes 64 blocks per panel for
1280 and is exploratory. Smoke runs four per development stream. Allow
roughly 7–12 minutes for Comprehensive on this CPU, estimated from eight
Smoke blocks in 1.44 seconds including analysis. One process, estimated
20–35 MiB disk, reserve 100 MiB and allow 512 MiB RAM. Peak memory,
power and energy unmeasured. Keep the same environment across restarts.

Under `%LOCALAPPDATA%\Almagest\L5D-1\PROFILE` the manifest binds the
source lock and runtime. Each immutable block saves its procedural key,
metrics and digest. Preserve partial evidence. Interrupted writes can be
regenerated. Stop on drift. Progress prints every 32 blocks. The launcher
audits before writing summary.json, XXXV.html and complete.json.
Audit and Analyze both recompute the report offline and check the seal.
They do not repeat inference or timing. The separate audit reconstructs
reference distances, question partitions, first fixed and disagreement
endpoints and equivalent outcomes, and checks selected arithmetic.
It does not independently parse every utterance, reproduce timings or
prove the validity of labels. Hashes detect drift, not malicious rewrites.

## Studio and exhibition

```powershell
.\scripts\l5d.ps1 Studio
.\scripts\l5d.ps1 Gallery
Start-Process .\target\XXXV.html
```

Enter one utterance per line. For piped text invoke
`target\m4-env\Scripts\python.exe experiments/l5d.py` directly.
Try this sequence in Studio.

```text
i want red or blue
no
make it yellow just this once
preview
preview
lune means a blue 5 petal flower
twins means 2 lune
count petals in twins
lune means a red 8 petal flower
count petals in twins
B: count petals in twins
/state
/history
/undo 9
/replay
/reset
/quit
```

Undo builds a new local history with that turn omitted and renumbers it.
The original is not persisted. The limit is 256 utterances of 256 characters.
Bare colours do not resolve questions. Yes selects the first alternative.
No selects the second. Unsupported text stays in history. No operation
grants permission. Gallery renders 18 scripted turns through the reader.
Use the slider to compare turns 10 and 11. The preference changes while
the commission stays blue. The first view is provisional. The middle pair
and layout are supplied by the artist. Writes are counted, not timed per
scene. A separate schedule checks palette, petal counts and radial distances.

## Engineering review, 2 January 2027

Development selection on 24 blocks chose 12 turns (34.17% delayed recall)
and colour (20.83%, tied with unit). The two Smoke streams are debugging
evidence only. Neither Standard nor Comprehensive was opened.

| Measure | First four | Second four |
|---|---:|---:|
| Familiar complete 16 | 4/4 | 4/4 |
| Structural variation complete 16 | 0/4 | 1/4 |
| Delayed recall gain over 12 turns | +85 pp | +70 pp |
| Disagreement recovery, discovered | 2/4 | 2/4 |
| Disagreement gain over fixed | 0 pp | 0 pp |
| Disagreement recovery, supplied | 3/4 | 1/4 |
| Graph / recursive / flat dependent use | 4 / 4 / 0 | 4 / 4 / 0 |
| 16 to 128 complete loss | 0 pp | 0 pp |
| Time saved over rebuilding every prefix | 98.45% | 98.47% |

The familiar grammar is supplied. Complete service checks event outputs
and the delayed response, with separate state probes. All long histories
include an earlier request and a correction. No rolling reader can recover
an absent original by inspecting a contradictory later request alone.
The incremental journal retains all events. Compression used about 14%
of the transcript bytes. Rebuilding every prefix is deliberately quadratic.

Colour, side, unit and draft status are the four binary axes. A separate
clause reader splits explicit alternatives. Missing a separator can discard
two candidates and even create accidental uniqueness. Inspect proposed,
open, wrong, objective and later together. Filtering is only deduplication.
One question is matched by count, with synthetic burdens 1–4 reported
separately. For uniform binary partitions, greedy Gini reduction and
expected elimination have the same ordering as split. The lookahead
uses I66's residual criterion. The studio's two-colour question is simpler.
F05 was 100% on both streams by construction because equivalence is
exactly observable and the simulated reply is reliable. It does not test
real-world uncertainty. Empty-denominator bootstrap draws are excluded.

Edited wording gained 83.33 pp on six authored probes. Only two of eight
broader variation probes worked. No wrong writes occurred on eleven
repeated protected contrasts, with three abstentions. These are repeated
templates, not independent safety evidence. The typed revision control
compares against writing every colour into the preference slot. The graph
did not improve on recursion. Formation uses synthetic choices and private
rankings. Domains other than botanical arithmetic mainly test typed slots.
The controls do not establish free dialogue, independent generalisation,
cross-session teaching, induction from examples, or novel predicate learning.
No learned reader, model ranking, optional inference or independent author
was admitted. F02, F06, F07 and F10 remain null. H4 and H6 cannot be
confirmed. Revisit with independent authors and open-ended replies under
a new registration. No inference about human preference is warranted.

During development a shared random stream broke audit reconstruction.
The locked version separates clarification and varies request distance.
The interruption mock was scoped to the interrupted call. Verification
passed with M4 Python 3.12.16 on Windows x64 Intel family 6 model 198.
Ran Ruff format and check on the six Python files, M4 unittest from
experiments for test_l5d, test_i66, test_lg4, test_iris and test_wort
(29 passed), Develop, Gallery, Preflight, Smoke, Audit Smoke, Analyze
Smoke and direct stdin replay. Rust checks passed with cargo fmt --check,
cargo clippy --offline --locked --all-targets -- -D warnings, cargo test
--offline --locked --all-targets and cargo build --offline --locked --release.
No Rust change, M1 benchmark, archived private replay or protected launch.

Actual inputs match the registration at 4acee94. Only original local
synthetic cases and project code were used. Development wording stays
out of protected generators. Release the inspected aggregate table under
CC0, guide under CC BY 4.0 and source under MPL-2.0. Generated pages,
records and keys stay local. No transfer, fitting, external influence,
new third-party material or change to historical population eligibility.
