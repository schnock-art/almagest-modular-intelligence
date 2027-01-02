# AMI bibliography and intellectual provenance

## L5C · 1 January 2027

The [Round 033 inverse-role diagnosis](docs/round033.md) and [Round 032 operation errors](docs/round032.md) motivated the [Round 034 design](docs/iris-protocol.md). The previously recorded Kim and Linzen COGS benchmark remains related work for omitted combinations. No benchmark items, models or results transferred. The isolated model-authored English frames are original controlled material from a related model, without independent human validation.

## L5B.1 · 1 January 2027

Najoung Kim and Tal Linzen (2020), [COGS: A Compositional Generalization Challenge Based on Semantic Interpretation](https://aclanthology.org/2020.emnlp-main.731/), EMNLP. Peer-reviewed benchmark research. First documented check after b22a9f7. Related to L5B.1g and prospective L5C split design. Our omitted slot combinations exercise a much narrower space. No COGS data, code or results imported, no reproduction or implied reuse rights.

## L5/1 · 1 January 2027

Kilian Weinberger, Anirban Dasgupta, Josh Attenberg, John Langford and Alex Smola. [Feature Hashing for Large Scale Multitask Learning](https://arxiv.org/abs/0902.2206v5), 2009, revised 2010. Research preprint, related method. First documented check after the L5B linear baseline was implemented at 1984fd8. The unsigned character and scene buckets here can collide. No transfer of theoretical guarantees, experimental results or source code. The immediate design motivation was the internal B3.2 goal-supply control and the L4A rewrite, as recorded in the [census](docs/l5a-protocol.md).

## I5 research provenance · 1 January 2027

The operator's I5 assignment supplied the four principles now recorded in [architecture](docs/architecture.md), the Two Futures intervention and the Garden framing. This is a project design contribution at the I5 decision, with earlier intellectual priority unknown. [I3.2](docs/i32-review.md), [M6](docs/m6-results.md), [R5.1](docs/r51-results.md) and [A4.5](docs/a45-results.md) are prior internal experimental evidence. Their finite comparisons motivate I5 and do not establish the developmental hypothesis. [I5 engineering results](docs/i5-review.md) are subsequent controls. No new external benchmark or empirical source entered the campaign.

This living register acknowledges the intellectual context of Almagest Modular Intelligence (AMI), distinguishes influences from independently developed related work and records candidates for future comparison. For citing AMI itself, see [CITATION.cff](CITATION.cff). For the experimental agenda and actual evidence, see the [research roadmap](docs/research.md) and the individual study registrations and reviews.

## How to read and maintain this register

- **Foundational influence:** ideas that project discussions identify as shaping the intellectual motivation or original direction of AMI. A citation added retrospectively is not proof that the exact publication was read before a particular design decision.
- **Later related work:** a source encountered or explicitly identified after the relevant AMI idea or design was formulated; record whether it provides an analogy, an independent result, a counterexample or a potential comparator. Publication date is not discovery date.
- **Benchmark candidate:** an external system or method proposed for evaluation, not an AMI result or an adopted dependency.
- **Chronology uncertain:** use this when the first encounter or influence cannot be established. Do not retroactively assign priority or present a similar result as independent validation of AMI.

For each new entry, record author(s), title, year/version, durable link, source type, relationship to AMI, affected branches, limitations and, when available, the first encounter or decision revision. Separate the history of the broad idea from the history of a specific paper or implementation. Keep contradictory and null findings alongside supportive ones. Record tested comparators and actual results in their study reviews rather than silently upgrading a bookmark to evidence.

Initial register assembled 31 December 2026. The lineage below reflects project discussions; first-reading dates and decision-level attribution are not comprehensively reconstructed.

## 1. Foundational intellectual influences

### Michael Levin and collaborators — multiscale cognition and developmental individuality

Levin's research programme was an intellectual influence on the discussions preceding AMI. The specific works below are retrospective bibliographic anchors, not a claim that every paper was consulted during the initial implementation.

- **Levin, M. (2019).** The Computational Boundary of a “Self”: Developmental Bioelectricity Drives Multicellularity and Scale-Free Cognition. *Frontiers in Psychology*, 10, 2688. [DOI: 10.3389/fpsyg.2019.02688](https://doi.org/10.3389/fpsyg.2019.02688). Hypothesis and theory article. Connects the boundaries of cognitive agents with the extent of the goals they can regulate. Relevant to I (developmental individuality), K (knowledge transfer) and X (integration), especially bounded agency and changes in the scale of coordination.
- **Levin, M. (2022).** Technological Approach to Mind Everywhere: An Experimentally-Grounded Framework for Understanding Diverse Bodies and Minds. *Frontiers in Systems Neuroscience*, 16, 768201. [DOI: 10.3389/fnsys.2022.768201](https://doi.org/10.3389/fnsys.2022.768201). Hypothesis and theory article. Motivates investigation of cognition across unconventional substrates through measurable capabilities rather than assumptions about implementation.
- **Levin, M. (2023).** Bioelectric networks: the cognitive glue enabling evolutionary scaling from physiology to mind. *Animal Cognition*, 26, 1865–1891. [DOI: 10.1007/s10071-023-01780-3](https://doi.org/10.1007/s10071-023-01780-3). Review. Relevant to the emergence of coordinated competencies across levels (M, I, K, X), repair and developmental plasticity.
- **McMillen, P., & Levin, M. (2024).** Collective intelligence: A unifying concept for integrating biology across scales and substrates. *Communications Biology*, 7, 378. [DOI: 10.1038/s42003-024-06037-4](https://doi.org/10.1038/s42003-024-06037-4). Perspective. Relevant to modular cooperation, hierarchical problem spaces and collective adaptation.

**Interpretive boundary:** biological results and theoretical frameworks motivate the AMI design questions; they do not establish that AMI has equivalent mechanisms, organism-like agency or subjective experience. Compare operational properties such as task success, repair, coordination costs and history dependence using controlled experiments.

### Carl Gustav Jung — individuation, shared structure and the collective unconscious

- **Jung, C. G. (1969).** *The Archetypes and the Collective Unconscious*, 2nd ed., Collected Works, vol. 9, part 1. Princeton University Press. [Publisher record](https://press.princeton.edu/books/hardcover/9780691097619/the-collected-works-of-c-g-jung-volume-9-part-1); ISBN 9780691097619. Especially the essays on the collective unconscious and individuation.

Jungian concepts featured in pre-AMI discussions about individuality, shared representations and the permeability of identity. This is a philosophical and psychological influence, retrospectively anchored to the collection; it is not evidence of an actual shared human information channel or a claim about the mechanics of Nodian learning. Relevant to I, K and R: distinguish common priors from learned and transmitted knowledge, test whether shared representations enable coordination without erasing developmental variation, and retain the genealogy of acquired capabilities. The architectural analogy is AMI's, not Jung's.

### Adrian Tchaikovsky — alternative architectures of intelligence

- **Tchaikovsky, A. (2015).** *Children of Time*. [Publisher record](https://www.panmacmillan.com/authors/adrian-tchaikovsky/children-of-time/9781447273318). Alternative cognitive architectures, collective computation and transmission of capabilities across generations.
- **Tchaikovsky, A. (2019).** *Children of Ruin*. [Publisher record](https://www.panmacmillan.com/authors/adrian-tchaikovsky/children-of-ruin/9781509865864). Distributed cognition, radically different cognitive architectures and communication across incompatible experiences.
- **Tchaikovsky, A. (2022).** *Children of Memory*. [Publisher record](https://www.panmacmillan.com/authors/adrian-tchaikovsky/children-of-memory/9781529087208). The nature of individual identity, memory and intelligence across different forms of organisation.

The series was a conceptual inspiration in discussions preceding AMI, particularly concerning heterogeneous minds, ecological intelligence and intergenerational knowledge (I, K, R, X). These are works of fiction and sources of research questions, not scientific findings or empirical support.

## 2. External engineering precedents and later comparisons

### LatentPort — communication through inference state

- **Villani, S. P. (2026).** *LatentPort: Beyond KV Cache - Cross-Model Transfer of Recurrent Memory in Hybrid Language Models: A 4B-to-9B Hybrid-State Handoff Without Target Prefix Replay*. [arXiv:2609.25053](https://arxiv.org/abs/2609.25053). Preprint; [software repository](https://github.com/LatentPort/latentport).
- Relationship: an external engineering precedent already recorded in the [M4/M5 roadmap](docs/research.md#m4-and-m5--two-different-uses-of-latent-representations). The precise initial encounter relative to AMI's original typed/latent-port design is not established here; do not imply derivation or independent confirmation of AMI merely from the overlap in terminology.
- Scope: the paper describes transferring inference memory between a specific architecture-matched model pair, with evaluation of continuation loss. This does not demonstrate arbitrary learned-port interoperability, semantic equivalence, multimodal transfer or safe exchange.
- AMI relevance: M, K, L and E. Include ordinary prefix replay, recipient-native inference, direct state reuse and learned bridges as appropriate; assess free continuation and task correctness, not only teacher-forced loss. Measure transfer and loading costs, CPU/GPU time, peak memory, and compatibility boundaries. Apply S admission rules before any transferred state is operationally trusted.

### LPTune — learned recurrent-state intervention

- **Villani, S. P. (2026).** LPTune, part of LatentPort. [Project documentation on PyPI](https://pypi.org/project/latentport/); [software repository](https://github.com/LatentPort/latentport).
- Relationship: later benchmark bookmark recorded 31 December 2026, after AMI's initial architecture and capability-learning studies. Separate from the cross-model handoff preprint above.
- Source type: developer-reported engineering results. The project describes an intervention applied to recurrent inference memory during generation without updating model parameters. The initially shared benchmark was a social-media report ([bookmark](https://lnkd.in/g4D4JynN)); its exact snapshot was not independently accessible during bibliography preparation. Current documentation may report a different panel. Do not combine the panels or treat the claims as replicated.
- AMI relevance: E, K, L and G. Test against the same unmodified model, prompt, harness and task set at matched correctness and coverage. Include all attempts (including failures), time, energy if measurable, tokens, intervention storage, application/loading overhead, transfer or training cost and compatibility. Compare with AMI's typed execution and hybrid routes when the task privileges really match. Any advantage remains a hypothesis until tested; retain negative outcomes.

### Symbolic regression — compact analytical capability discovery

- **Cranmer, M. (2023).** *Interpretable Machine Learning for Science with PySR and SymbolicRegression.jl*. [arXiv:2305.01582](https://arxiv.org/abs/2305.01582); [project](https://github.com/MilesCranmer/PySR).
- Relationship: later comparator already proposed in the research roadmap for offline analytical or hybrid capability discovery, not a claim about the origin of AMI's automatic cable learning. Relevant to E and M. Compare discovery cost, held-out accuracy, admissibility, execution cost, and lifetime amortisation against direct and learned routes. No AMI comparison is asserted here.

### TinyASR — lightweight local speech perception

- **TinyASR** (software; exact intended revision to be confirmed). [Candidate upstream repository](https://github.com/dkaraush/tinyasr).
- Relationship: later speech/audio research bookmark, not an adopted module. ASR is speech-to-text, not text-to-speech. Relevant to future local perception and language experiments. Confirm the intended repository and revision, licensing for code and model weights, target languages, CPU real-time factor, memory and transcription accuracy before committing to an experiment.

### Cryptographic agility

- NIST, [Considerations for Achieving Crypto Agility: Strategies and Practices](https://csrc.nist.gov/pubs/cswp/39/upd1/considerations-for-achieving-crypto-agility/final), CSWP 39 Update 1 (29 June 2026). Engineering guidance on replacing cryptographic mechanisms while maintaining operations.
- NIST, [Cryptographic Algorithm Transition Timelines](https://csrc.nist.gov/News/2026/accelerating-cryptographic-algorithm-transition) (30 December 2026). Policy announcement illustrating how migration schedules can change.
- **Relationship to S and E.** AMI already contemplated replaceable cryptography. On 31 December 2026 we made agility a foundational S requirement and proposed the [S9 migration study](docs/research.md#s9--cryptographic-migration-and-recovery). These sources motivate the design and cost measurements. They neither validate AMI recovery nor prescribe a universal timetable for independent trust domains.

### Offline replacement opportunity

L. A. Belady, [A study of replacement algorithms for a virtual-storage computer](https://ieeexplore.ieee.org/abstract/document/5388441), IBM Systems Journal 5(2), 1966. Research article. Recorded during R5 design on 31 December 2026 after choosing an offline comparator. Earlier familiarity uncertain. The [M6/R5 study](docs/m6-protocol.md) uses a farthest-next-use comparison with optional bypass. It bounds unit-cost hits under a slot limit. It does not predict elapsed time with unequal acquisition and monitoring costs. No external implementation or data imported.

On 1 January 2027 [R5.1](docs/r51-protocol.md) retained the same Belady comparison for resident hits only. A compact hit, a file read and a full reconstruction have different costs. The offline bound does not optimise tier choice, invalidation, persistent writes or authority checks. No new external implementation, data or benchmark entered this extension.

### InfronAI Qwen4-35B-A3B-Cyber

[InfronAI, Qwen4-35B-A3B-Cyber](https://huggingface.co/InfronAI/Qwen4-35B-A3B-Cyber) · Developer model card and LoRA adapter. Encountered via a LinkedIn post on 1 January 2027, after the S design. Proposed for [defensive task generation](docs/research.md#security-experiments-beyond-the-passport) in S, with E tracking cost. Independent review is a secondary question. The developer reports 249/288 held-out task passes with the adapter versus 75/288 for the base model. Those scores establish neither question quality nor grading reliability. AMI has not tested the model or imported its weights.

## 3. Evidence and attribution practice

[A4.5 census](docs/a45-census.md), 1 January 2027. The project uses adjacent-pair substitution as an experimental compression heuristic, the existing A4.2 correspondence search and the R5.1 collision construction. No outside implementation, empirical benchmark or published performance claim was imported. The internal lineage supports attribution of supplied vocabulary and controls. It does not establish priority for the underlying algorithms.

An external result that resembles an AMI finding is useful context, not a replication unless the question, controls and measurements justify that claim. For future reports, identify which external work was known at registration, which was found afterwards, and which was used directly. If an outside result challenges a hypothesis, register the disagreement and revisit the relevant controls rather than selectively citing agreement.

Maintain this bibliography alongside the [agent instructions](AGENTS.md), [licensing rules](LICENSING.md), [third-party register](THIRD_PARTY_NOTICES.md) and [experiment procedure](docs/experiment-licensing.md). Listing a source does not grant rights to import its code, weights, datasets, artwork or text, nor does it establish endorsement of AMI by any cited author.

## Round 036 · later proposed evaluation resources, 2 January 2027

First documented LG4 selection at the operator's request after Round 035.
Earlier awareness uncertain. Neither source informed the original Wortschatz.

* Open English Wordnet Community. [Open English Wordnet 2026](https://github.com/globalwordnet/english-wordnet/releases/tag/2026-edition),
  standard GWA XML. Curated lexical database derived from Princeton WordNet.
  L-G4.7 and L-G8 candidate for sense lookup, graph masking and scaling.
  Publisher counts and example associations are resource descriptions.
  Missing edges carry no negative label. No local corpus result.
* Universal Dependencies contributors. [English Web Treebank v2.17](https://github.com/UniversalDependencies/UD_English-EWT/tree/r2.17),
  15 November 2025. Converted and manually corrected dependency treebank.
  L-G4.8 grammatical comparator only. Text rights and privacy require
  separate review. Dependency labels cannot verify semantic execution.
  [Use decisions](THIRD_PARTY_NOTICES.md).

## Round 037 · L-G4.9

Subsequent use of the [Round 036 resources](docs/round037.md) for a
read-only negative control. Open English Wordnet 2026 remains one curated
source. An alternate path can establish an ancestor but does not certify
a missing direct edge. No independent lexical comparator introduced.
See the [architectural census](docs/night.md) for internal precedents.

## I6.1–4 · Testing combinations

Richard Kuhn, Raghu Kacker and Yu Lei. [Practical Combinatorial Testing](https://csrc.nist.gov/pubs/sp/800/142/final).
NIST Special Publication 800-142, October 2010, DOI 10.6028/NIST.SP.800-142.
Technical guidance, related work for I6.2 and I6.4. First documented here
on 2 January 2027 after the development selection at 234b143. Earlier
awareness unknown. The brief already requested pairwise and higher-order
testing. AMI uses original truncated polynomial designs. No NIST software,
coverage certificate or replication of empirical results. A short prefix
can miss interactions even if a complete array would cover them.

## Learning through play · 2 January 2027

Project discussion following Round 038. Schnock proposed giving two
Nodians the rules of chess and observing what they learn through play.
This is a [future I/K benchmark idea](docs/imagination.md#learning-through-play).
No chess engine, game records, external implementation or results were
used in this proposal.

## B2.3 school curriculum · 2 January 2027

Schnock proposed testing letters before words and addition and subtraction
before multiplication after [Round 041](docs/l5d1-results.md). This is a
prospective AMI design hypothesis. The [source register](docs/external-language.md)
records the existing external corpora and model terms. The first pilot uses
original prompts only. No human developmental claim follows.
