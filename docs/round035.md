# Round 035 | What did the Wortschatz add?

[Registration](wort-protocol.md) · [Engineering and exhibition](wort.md) ·
[Read-only reduction](../experiments/audit_round035.py) · [Round 034](round034.md)

**Keep conventional grammar as the reference implementation for this task.**
Both authored readers reconstructed every canonical intention on both
panels. On matched timed requests the linear parser took about a third
of the graph reader's time. The graph makes competing senses and source
spans inspectable. This experiment establishes no accuracy premium for
that representation. It also gives a demanding acquisition baseline.
A substitution dictionary produced exactly the same outputs as both
definition readers for every name.

## Forecast ledger

2 January 2027. The left column of results is the scoring panel. Keep
confirmation separate. Differences are signed percentage points.
Brackets give registered descriptive 95% family-block ranges, 2,000
draws with seed 35. Constant results have point ranges. There are only
four family pairs per panel. The three fixed weight seeds repeat the
same texts and the same deterministic graph. No population inference
or multiple significance tests.

|Forecast|Protected|Confirmation|Basis per panel|
|---|---:|---:|---|
|F01 inverse exact|100% [100,100]|100% [100,100]|1,152/1,152|
|F02 vs grammar|0 pp [0,0]|0 pp [0,0]|Both 1,152|
|F03 noun span gain|+50 pp [0,100]|+25 pp [0,75]|Ablated 576 and 864 / 1,152|
|F04 independent roles|Unavailable|Unavailable|Same-author proxy 2,304/2,304 [100,100]% on each|
|F05 vs frozen slot on held tuples|+43.229 pp [22.743,54.514]|+52.604 pp [50,55.208]|576 vs 327 and 273 / 576|
|F06 complete sets at four|100%|100%|96/96|
|F07 fewer complete scores|97.917%|97.917%|192 vs 9,216|
|F08 wrong commitments per request|0%|0%|0/384, zero commitments|
|F09 verified structured acquisition|100%|100%|168/168 including 24 refusals|
|F10 natural minus structured|0 pp|0 pp|168 vs 168|
|F11 graph / slot warm median|0.185921×|0.184028×|10.3/55.4 and 10.6/57.6 µs|
|F12 100× / base median|0.980583×|0.990566×|10.1/10.3 and 10.5/10.6 µs|

The stored fourth field is the procedural proxy. Exclude it from any
independent-author forecast score. Timings use 1,440 observations per
arm per panel. F06–10 are deterministic censuses. No additional seeds
or repetitions enter those denominators.

## Decisions and diagnostic checks

**H1 missed on both panels.** Development froze graph and linear grammar
at 1,728/1,728 each. Both then achieved 2,304/2,304 on each full panel,
including both perspectives. The required five-point margin was absent.
The earlier Smoke failure on “near here” remains. Neither Study panel
tests that restriction. These controlled sentences label the operation
up front and use disjoint colour palettes for targets and anchors.
The linear comparator can identify entity roles from palette membership.
The graph reader additionally checks noun number. Its ablation assumes
the first colour names the target. Every lost row was rejected by typing,
with zero wrong returned tuples. On inverse rows the ablation covered
two of four families on primary and three on confirmation, each family
either wholly covered or wholly lost. F03 therefore measures the cost of
this particular ordering assumption. It cannot isolate a general benefit
of dependency parsing.

**H2 passed on both panels.** The held slot counts by seed 51/52/53 were
87/120/120 and 83/96/94 out of 192 each. The equivalent conventional
grammar gain is exactly as large. The supplied construction rules and
mathematical inverse explain what these readers can do. There is no
evidence here of autonomously acquired grammar. Round 034 used different
wording, populations and prediction routes. Do not claim a longitudinal
jump from 21.88% to 100%.

Post-hoc decomposition of all 2,304 slot predictions in each panel:

|Frozen reader outcome|Protected|Confirmation|
|---|---:|---:|
|Exact|1,308|1,092|
|Direction alone wrong|840|1,120|
|Query operation alone wrong|108|60|
|Both wrong|48|32|
|Any colour or shape error|0|0|

Direction occurs in 888/996 and 1,152/1,212 errors. Shape never varies.
The hybrid kept graph binding but predicted operation and shape. It
recovered 2,148 and 2,212 exact tuples. All remaining errors are accounted
for by operation selection. The direct flat route scored 652 and 627,
the role head 1,124 and 1,020, the pronoun rule on learned slots 1,348
and 1,380, and the development cue ranking 1,152 and 1,440. The original
execution audit checked bindings against a coordinate oracle on two
scenes per row. The selected goal and both observed outcomes matched
throughout. This is a controlled preview with supplied evidence.

**H3 passed on both panels.** At four, indexed and exhaustive search
returned identical sets and actions on all 192 eligible controls per
panel. Each served all 96 unique requests. One candidate never recovered
both alternatives. Two already sufficed for every disjunction, including
flat retrieval. At four, flat retrieval scored 384 tuples and retained
192 correct alternatives. The indexed route scored 192. The exhaustive
route scored all 96 catalogue tuples per request. These are four-field
compatibility checks. All arms share the authored parse. The node counter
adds token count and scores, while edges count stored links. These
proxies do not measure physical memory accesses or independently
discovered senses. The budget limits scoring, not all upstream work.

The indexed route clarified all 96 disjunctions and rejected all 288
negations, exclusions and conflicts. It also rejected all 96 missing
concepts. Conditional error among commitments is undefined on F08.
A blanket veto can pass this test. There is no evidence of successful
negation or exclusion execution. On 11 primary and 10 confirmation
disjunctions, the two readings gave the same answer on the first scene
and different answers on the second. This supports retaining alternatives.
The audit examined consequences after parsing. They did not select a plan.

**H4 passed on both panels against the absent reader.** The absent arm
verified 0/168. Each successful arm handled 72 drawings, 72 factual or
arithmetic responses and 24 explicit contradictions. Each name received
a fresh ledger. The dictionary control gave “flower” the same supplied
properties and rewrote the name. Identical outputs include the geometry.
Only 13 and 14 distinct colour/petal combinations occurred among 24
names per panel, nine combinations shared. The natural reader accepts
one definition template. The flower path bypasses the frozen specialist.
This demonstrates useful local composition with unchanged weights.
It leaves multi-entry interference, genuine concept invention, correction,
cross-instance K transfer and the need for graph storage unsettled.

**H5 passed narrowly in scope on both panels.** Increasing form keys
from 26 to 260 to 2,600 preserved all timed predictions. Serialized
index size grew from 5,142 to 43,890 to 439,392 bytes. Median construction
time rose from 28.5 to 1,830.2 µs on primary and 29.7 to 1,969.1 µs on
confirmation. Graph p95 at the three sizes was 11.0/10.8/10.7 and
13.4/45.705/11.5 µs. Preserve the intermediate tail spike. No cause
was established.

The timed subset covers only the first family, 64 count and 32 existence
requests, with no negative operation. Linear grammar took 3.3 µs median
on both panels at equal exactness. Frozen slot exactness on this subset
was 38.89% and 50%. F11 compares matched inputs at unequal quality.
Timing excludes execution and uses fixed arm order. Unused keys leave
the active neighbourhood unchanged. Near-unit F12 provides no evidence
of a speedup or a scaling law. The process used 112,537,600 peak working
set bytes, about 0.267 s startup and 8.23 s total on Windows Intel64
family 6 model 198, M4 Python 3.12.16, NumPy 2.2.6, one numerical thread.
The operator recorded 7,233,206 bytes on disk. Energy was unavailable.

## Development observations and next test

The eleven authored lexical probes give candidate recall of 5/11 flat,
6/11 normalized and 11/11 with either all graph senses or contextual
selection. The graph returned 24 candidates and accepted one singleton.
The tiny contextual rule identified all eleven intended senses and
accepted four supported readings. Both first-entry baselines accepted
three wrong senses. These are development examples. The prefix probe
reused token spans and removed the absolute reading at “of” without
execution. It did not test general incremental graph revision.

Proceed to **full L-G4**. A discriminating test would teach multiple
names for the same base noun simultaneously, query mixed scenes, change
one definition and verify unaffected names and prior evidence. Compare
a per-name dictionary with identical validation and revision resources,
including a simple linear parser. Require fresh independent wording,
overlapping role palettes, explicit exceptions, false and unknown facts,
unseen combinations, rollback and local student admission. Separate
acquisition from grammar discovery and measure update costs as well as
lookup. Leave L5D, L-G5, L6 and X2 in sequence. No production promotion
or B3 rerun follows from these results.

## Provenance and reproduction

The operator completed Study, Audit and Analyze. The separate
[review script](../experiments/audit_round035.py) reads the original
private store without importing the experimental interpreter. It checks
source and weight digests, freeze, opening and panel seals, re-counts
the crosses, reads role edges, rechecks geometry and answers, recomputes
the registered ranges, points and gates. It relies on the original
reference labels, execution audit, recorded search counters and timings.
It is an independent calculation by the same author, with no independent
linguistic adjudication. The source manifest pin is
`52c9204766c4945d6807b0b877d87f654dd5a28fa3d4aef9094444e93bf6731b`.
The original registration and input bytes remain frozen.

```powershell
.\target\m4-env\Scripts\python.exe experiments/audit_round035.py
```

Inputs followed the [registered rights](wort-protocol.md) and
[notices](../THIRD_PARTY_NOTICES.md). Original model-authored wording,
procedural crosses, supplied concept, frozen local AMI weights and
existing NumPy only. No further fitting or external data. Retire both
panels, names, scenes, templates and opened controls. Keep raw traces,
weights and generated identifiers private. Only inspected original
aggregates are eligible under the project release terms. No onward
teaching, publication or grant follows from this review.
