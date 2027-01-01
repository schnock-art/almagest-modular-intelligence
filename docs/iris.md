# L5C/1 | A Matter of Perspective

**Study completed.** See [Round 034](round034.md) for the audit and decisions. The launch instructions below are historical. Preserve the opening and use Analyze for saved results.

[Round 034 registration](iris-protocol.md) · [Round 033 failure](round033.md) · [Operator](../scripts/iris.ps1)

## Operator instructions

Use Windows PowerShell at repository root with the existing M4 Python
3.12.16 and NumPy 2.2.6. The gallery additionally uses the installed
O1 renderer. No downloads. Smoke is separate and already complete here.

**The following single command trains, freezes, opens the one protected
Study, audits and reduces it.** Leave the terminal running with Codex closed.

```powershell
& .\scripts\iris.ps1 Resume -Profile Study
```

Allow 1–4 minutes on the engineering CPU. This extrapolates from Smoke,
including larger phrase overlap checks, three fits per configuration and
two inference passes. Reserve 1 GiB RAM and 512 MiB free disk. One
numerical thread requested, GPU and VRAM zero. Disk and 600-second
per-invocation limits checked at writes. RAM is a planning allowance.
No background jobs. Existing files are checked and never replaced by
new measurements. A partial unit restarts at model or seed granularity.

For staged operation use the following instead. The first block stops
before the protected opening.

```powershell
$run = '.\scripts\iris.ps1'
foreach ($m in 'DryRun','Preflight','Develop','Train','Freeze','Status') {
    & $run -Mode $m -Profile Study
}
```

```powershell
foreach ($m in 'Evaluate','Audit','Analyze') {
    & $run -Mode $m -Profile Study
}
```

After interruption run Resume on the same profile and root. Keep this
checkout, byte representation, environment and private storage unchanged.
Keep a private transcript for failures. A seal mismatch requires an
intact backup or investigation. Never change roots to reopen the panel.
The local digests check drift, without authenticating malicious edits.

For scientific review use the saved reduction without inference.

```powershell
& .\scripts\iris.ps1 Analyze -Profile Study
$study = Join-Path $env:LOCALAPPDATA 'Almagest\L5C-1\Study'
(Get-Content "$study\summary" -Raw | ConvertFrom-Json).data.forecasts
```

Read summary, inventory, overlap and dev-51 through dev-53 locally.
Record signed estimates, denominators, cluster intervals, seed and family
variation and all failed decisions. Check whether failures arose before
candidate generation, during discovery, at ranking, at binding or during
the clarification exchange. Retire every opened group. Do not publish
raw evidence or use these groups as fresh L5D, L6 or X2 evidence.

## Architectural census

| Responsibility | Existing access and new intervention |
|---|---|
| Surface language | L1 prefix parser and L4A rewrite remain separate. L5B.1 reproduced inverse wording failures. The experimental ridge heads receive hashed words, character fragments, participant order and pronoun features. |
| Roles and relations | L1 ami.goal.v1 represents a target, one reference and one relation. L5C learns expressed direction and a reference reversal bit. Swapping left/right or front/behind is supplied algebra. A direct canonical slot head and flat head share features. |
| Binding and execution | L1 checks scene type, coordinate frame and evidence. B1 filters, relates and quantifies. An independent sorted order oracle checks member identity. The replay auditor separately uses signed coordinate comparisons. No answers enter the interpreter. |
| Interpretation alternatives | Unlike supplied Round 033 pairs, slot scores generate rankings. Authored vocabulary constraints and explicit marker expansion reorder candidates. Eligible outputs remain tentative. A constraint-free ranking and random order share the same returned budgets. |
| Constraints and contextual evidence | An authored guard rejects unknown clauses and quantities. Missing colour or nonunique anchors prevent preview. Two explicitly supplied scene scopes model present versus changed evidence. No implicit memory, inherited M6/R5 authority or automatic transfer. |
| Clarification | A varying slot selects one question. A separate closed reply parser preserves other slots and refuses additional clauses, ambiguity or withdrawal. The response is scripted, outside training. No dialogue persistence, recovery grant or production dispatch. |

## Implementation lock and interpretation limits

Implementation dc8608c. Seeded feature hashing changes collisions in a
deterministic ridge fit with penalty 5. The fits share six paired training
constructions. Trainable outputs include flat, semantic slots, literal
direction and reversal. Catalogue hashes cover deterministic lessons.
Different colours are reserved for target and reference. Order varies
but colour class can identify roles. No claim about identical-colour
binding. The role and direct routes share inputs, with different label
structure. Pronoun-triggered inversion uses predicted literal slots.
Gold supply is checked by the executor on every row. The 24-goal
bilinear control uses the earlier cross architecture, new answer-only
training and all possible side counts. Its paired answer rate has no
semantic certificate. Old models have a different vocabulary and are
kept in their historical audits.

|Valid goals|Observed tuples|Omitted tuples|
|---:|---:|---:|
|24|19|5|
|48|36|12|
|96|72|24|
|192|144|48|
|384|288|96|

All combinations independently executable. The 384 catalogue adds cube
filtering to unrestricted objects. A new combination here requires no
new capability or primitive. The forward control reuses one template
across changed scenes. The blind inversion panel has 768 rows per seed.
Only its author was isolated from candidate rules. Model-authored
templates are committed as original generator source. Instantiated rows,
predictions and fitted outputs stay local. Exact and masked template
overlap with training and development is fatal. Near overlap counts
normalised trigram Jaccard >=0.85. Shared intentions are deliberate.
The checks cover local generator splits, not private historical corpora.

Two procedural challenge frames in each direction yield 384 held rows
per seed at the largest scale and 20 matched small rows per seed.
The held flat classes have no positive labels. Report the absolute
slot service rate alongside its relative advantage. Multiplicity is
handled by descriptive gates only. Bootstrap intervals are conditional
on this finite frame inventory. The four procedural frame-direction
groups do not imply four independent authors.

Discovery sorts all 384 tuples, then applies lexical compatibility.
Budgets restrict returned candidates, not search work. Structured
top four may contain irrelevant padding. Only supported readings may
proceed. Two ambiguous constructions intentionally lack a supported
lexical expansion. The control grammar uses terse operation names.
It cannot stand in for unbounded speech. Ten ambiguity families and
eleven incompatible or evidence-deficient controls each have 96 blocks.
One or two observations define the answer scope. All material cases
are offered an informative scripted reply, including generator failures
in F07. No pre-reply preview earns verified material service. Declining,
unhelpful and ambiguous replies are checked as vetoes. The always-defer
reference has zero preview coverage. F06 includes incompatible requests,
so inspect action counts and the material-only comparison too.

F10 is a ratio of pooled warm medians. Fifteen repeated passes over
the same twenty requests at each scale and seed provide 900 timings
per endpoint. Dense and nonzero-row inference are both executed, dense
first, outputs checked. Slot timing excludes flat classification, search
and solver. Shared weight files include other heads. The separate
development width control fits 128 to 2,048 buckets on 24 goals using
matched training text. Linear, log, square-root and saturating fits
reserve the highest point and report error with paired row resampling.
Timing repetitions share hardware and requests. No asymptotic claim.
Loading includes hash checks. Energy, peak RSS and isolated cold-start
latency are unavailable.

## Engineering review and exhibition

First disposable pilot had zero exact development matches for both
robust mechanisms. Added two paired training constructions and order
interactions to every head before protected access. In the final seed
51 development comparison flat scored 33/192 versus slots 0/192,
repair 32/192 versus augmentation 28/192. Study pools development over
three seeds. The original registration remains intact.

Final Smoke took 5.47 seconds and 3,678,617 bytes including the gallery
on Windows Intel64 Family 6 Model 198. The single mock reversal template
got **0/96** exact learned reversals versus 54/96 flat and 64/96 with
the authored cue. No learned swap was predicted. Paired answers still
agreed 15/96 times. Complete top-four coverage was 64/86 material rows.
Each of the 64 informative replies was resolved correctly. Verified
largest-scale novel slot service was 40/192. Dense inference was
61.4 microseconds median there, compact 62.15. Engineering observations
only. No Round 034 forecasts scored.

```powershell
& .\scripts\iris.ps1 Smoke
& .\scripts\iris.ps1 Gallery
Start-Process "$env:LOCALAPPDATA\Almagest\L5C-1\Smoke\perspective.html"
& .\target\m4-env\Scripts\python.exe -m unittest discover -s experiments -p test_iris.py
```

Exhibition XXIX uses eight scripted readings and two interactive garden
states. AMI execution and the independent oracle check the reference
selections. The L4A renderer checks raster membership colours. The
specialist may disagree with the illustrated reference. This gallery
is outside all experimental denominators.

Codex engineering review under the registered terms. Only local original
synthetic examples, the independently authored template source, existing
NumPy and AMI/O1 rendering code. No external data, private teaching,
human evidence, model promotion or production changes. Inspected original
aggregates may follow project release terms. Preserve the private stores.
Reconcile actual Study use and release choices after operator execution.
