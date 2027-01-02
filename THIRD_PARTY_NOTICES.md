# Third-party notices and dataset register

## B2.3 school use · 2 January 2027

For new studies the [purpose register](docs/external-language.md#school-use-addendum)
supersedes the earlier evaluation-only defaults below only for the listed
uses after their conditions are met. Preserve all earlier study restrictions.
[Candidate generation](docs/b23.md) uses original prompts only.

## Wort/1 ? 2 January 2027

[Scope](docs/wort-protocol.md), [engineering use](docs/wort.md) and [Study review](docs/round035.md). Original local synthetic controls, user-supplied concept, historical AMI weights and existing L5/1 NumPy installation only. No new external dataset, model, dependency redistribution or operational teaching.

## L5C/1 · 1 January 2027

[Registration](docs/iris-protocol.md) and [engineering review](docs/iris.md). Original synthetic training and model-authored evaluation templates, previously installed NumPy and O1 renderer under the L5/1 notices. No third-party corpus, external weights, dependency redistribution, teaching or licence transfer.

## L5B.1 · 1 January 2027

[Input decisions](docs/rose-protocol.md) and [engineering review](docs/rose.md). Local reuse of original L5 synthetic evidence and frozen weights. Same M4 NumPy and O1 rendering dependencies as L5/1. Only original procedural training data for new models. No external benchmark material, dependency redistribution, model publication or teaching.

## L5/1 · 1 January 2027

[Register](docs/l5a-protocol.md) and [actual use](docs/l5.md). Original synthetic controls only. Existing M4 NumPy 2.2.6 (NumPy Developers, BSD terms and bundled notices in the installed distribution) and existing O1 renderer for trusted gallery readback used locally. No dependency redistribution, external datasets, downloaded weights, library teaching or private release.

Reviewed 2026-12-29. This register covers the four external releases enabled by [B1](docs/b1-review.md). The [registry](experiments/b1_registry.py) records exact source URLs, archive ranges, sizes and SHA-256 pins. Use the [benchmark ledger](docs/benchmarks.md) for split history and exclusions. Use the [experiment procedure](docs/experiment-licensing.md) for changes.

**Current AMI scope** is local evaluation from the pinned inputs and release of original aggregate measurements after checking for source content. A training split name does not approve training. Reassess training, adaptation, redistribution, publishing examples, challenge submission and sharing learned material separately. These are project decisions. Upstream terms may permit wider uses.

| Key and release | Attribution and licence evidence | Evaluated input and publication boundary |
|---|---|---|
| CLEVR v1.0 | Justin Johnson et al., Facebook, 2017. [Publisher and paper](https://cs.stanford.edu/people/jcjohns/clevr/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Image-free archive. AMI joins scene, question and program data, groups by image, samples and computes aggregates. Retain credit, source and licence link and identify changes when sharing covered material. |
| GSM8K | OpenAI, 2021. [Dataset card](https://huggingface.co/datasets/openai/gsm8k), [MIT notice at 3101c7d](https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/LICENSE) | Original train and test JSONL, local grouped sampling and arithmetic evaluation. Worked solutions stay evaluator-only. Preserve the full copyright and permission notice with copies or substantial portions. |
| DocLayNet 1.0.0 | IBM, Pfitzmann et al. [Release](https://github.com/DS4SD/DocLayNet), [dataset card](https://huggingface.co/datasets/docling-project/DocLayNet), [CDLA-Permissive-1.0](https://spdx.org/licenses/CDLA-Permissive-1.0.html) | Core ZIP validation and test COCO annotations only. AMI groups documents and computes geometric checks. For shared data retain provider credits and the agreement or a link, and mark enhanced files. Distinguish computational results under sections 1.10 and 3.4. Page images and source documents require separate review. |
| SCAN add-primitive jump | Brenden Lake and Marco Baroni. [Project](https://github.com/brendenlake/SCAN), [Facebook BSD-style notice at c4b756c](https://github.com/brendenlake/SCAN/blob/c4b756cbc010d75c912f16c42c8f15dc6b7e6c8f/LICENSE) | Local train/test command files and compositional scoring. The pinned notice names CommAI-env software. Keep command-file redistribution and expanded use on hold pending scope confirmation. Retain copyright, conditions, disclaimer and non-endorsement terms. |

## L4A scope

The [L4C reanalysis](docs/l4c-benchmarks.md#external-reanalysis) reuses the same 256 previously consulted CLEVR v1.0 groups and cached programs. [Agreement counts](docs/l4c-external.json) retain the CLEVR credit and CC BY 4.0 notice above. No additional benchmark was acquired.

The [L4A review](docs/l4a-review.md#release-and-provenance) records unchanged local CLEVR v1.0 use under the entry above, including source, credit, licence and modifications. Retain those notices with [derived scores](docs/l4a-external.json). Do not apply the original-data dedication to external inputs. No other new dataset, model or dependency was acquired. COGS, CFQ, SNLI and expanded SCAN use remain outside this approval.

## Other inputs and dependencies

The [candidate screen](docs/benchmarks.md#candidate-register-and-licence-screen) is a shortlist. All other external datasets remain on hold until independently reviewed and registered. Never use a repository's code licence alone as evidence for its data, annotations, embedded images or model weights.

- [Cargo.lock](Cargo.lock) and [perception requirements](perception/requirements.txt) identify software dependencies. Review the release actually shipped, including transitive and native components, and bundle applicable upstream licence texts and notices with distributions. This register is not a complete binary distribution notice bundle.
- [OCR provisioning](perception/model.py) pins Tesseract tessdata_fast 4.1.0 English weights. [E4.2 model records](docs/e42-models.json) identify local models. Their upstream terms apply independently. Model metadata does not grant permission to redistribute weights or training data.
- Keep private recordings, cached datasets, selected benchmark IDs, raw responses and private checkpoints out of Git. If a package will include third-party material, review each included component and ship required notices with it. A link in this register may be insufficient.

## L4D local evaluation

[Registered uses](docs/l4d-protocol.md) and [review](docs/l4d.md). [CLEVR v1.0](https://cs.stanford.edu/people/jcjohns/clevr/), Justin Johnson et al., Facebook 2017 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Sampled 256 additional validation groups, converted programs and compared aggregate answer and structure scores. No raw redistribution or fitting. Existing [E4.2 Qwen2.5 Coder assets](docs/e42-models.json) at [exact L4D digests](docs/l4d-pilot.json) used locally under their own Apache terms. No model redistribution, external service, teaching or training.

## B2 local generation and replay

[Protocol](docs/b2-protocol.md) and [release review](docs/b2-review.md). Reused the two installed Qwen2.5 Coder assets at [L4D digests](docs/l4d-pilot.json) under the existing Apache terms for offline local generation, classification and verification. No acquisition, model distribution, publication of raw outputs, fitting or teaching. Existing L4D synthetic fixtures served only as an overlap control. No new external benchmark material.

## Optional external linguistic collections

[External linguistic releases](docs/external-language.md) and [local acquisition review](docs/external-acquisition.md) register MASSIVE 1.1, Taskmaster-1 and -4 dialogues under CC BY 4.0, SGD and SGD-X under CC BY-SA 4.0, and the existing MIT GSM8K pins. Preserve upstream terms and credits. Local text evaluation only. No model conditioning or training.
## B2.2 local reviewer

Google Gemma 3 4B, installed Ollama digest in [E4.2 inventory](docs/e42-models.json), under [Gemma terms](https://gemma.ai/resources/terms/). Local synthetic semantic review only. No redistribution, training or transfer. See [study review](docs/b3.md).

## L-G4/1.1 · 2 January 2027

[Registration](docs/lg4-protocol.md), [external diagnostics](docs/lg4-diagnostics.md)
and [actual engineering use](docs/round036.md). Historical L5C weights
and NumPy under Wort/1, private verification and synthetic evaluation only.
No redistribution of dependencies, lessons or checkpoints.

* [Open English Wordnet Community](https://en-word.net/), [standard 2026 XML](https://github.com/globalwordnet/english-wordnet/releases/tag/2026-edition).
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Derived from WordNet 3.0, copyright 2006 Princeton University.
  Conditional private diagnostic use only. Preserve the [full Princeton
  notice](https://wordnet.princeton.edu/license-and-commercial-use)
  including title, disclaimer and publicity restrictions on every copy
  including internal modifications. Retain community attribution, links,
  licence, notices, release receipts and changes together with the data.
  Changes are case folding, projection, masking, indexing and aggregate
  counting. Fetch stores notice pages and licence in the private directory.
  No endorsement. Hold training, onward lessons and redistribution.
* [UD English EWT r2.17 README](https://github.com/UniversalDependencies/UD_English-EWT/blob/r2.17/README.md)
  and [licence](https://github.com/UniversalDependencies/UD_English-EWT/blob/r2.17/LICENSE.txt).
  Annotations copyright 2013–2021 Board of Trustees of The Leland Stanford
  Junior University. Annotations and database rights under CC BY-SA 4.0.
  Preserve attribution, change history and share-alike for shared adaptations.
  Underlying web texts include other rights holders and potential personal
  material. Hold acquisition and all corpus use pending separate clearance.
  The adapter has only seen an original synthetic CoNLL-U control.
* No Gutenberg works selected or acquired. Recheck exact edition, use,
  audience and jurisdiction before changing any hold. No project licence
  applies to upstream inputs.

### L-G4/1.1 acquisition addendum

After HTTP 403 on the Princeton HTML notice, retain the complete
[official distribution licence](https://wordnetcode.princeton.edu/3.0/LICENSE)
as princeton-3.0.txt with its own receipt. Same private use restrictions.
See [acquisition record](docs/round036.md).

## Round 037 · Night/1

[Registration](docs/night-protocol.md), [lock](docs/night-lock.md) and
[actual use](docs/round037.md). Reuse existing local Rust dependencies,
NumPy, Wort/1 checkpoint integrity checks and unchanged LG4-1.1 receipts.
The retired Open English Wordnet 2026 comparison reads existing aggregate
counters and rehashes files in place under the preceding acquisition
addendum. No new extraction, external teaching, distribution or licence
change. Synthetic lessons remain local. EWT and literary acquisition stay
on hold. Review before changing audience or purpose.

## Round 038 · I6/1

[Input record](docs/i6-protocol.md), [artwork and local transfer](docs/i6-addendum.md)
and [review](docs/round038.md). Reuse Night/1 only for local historical
checks, existing Rust dependencies, NumPy and the O1 local SVG encoder.
No external training examples, media or new dependency. No redistribution
of private outputs or external components. Review changes of use.
