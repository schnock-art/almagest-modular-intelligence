# AMIxandria | External text collections

## Preflight 2026-12-31

Codex review under [procedure](experiment-licensing.md) and [register](../THIRD_PARTY_NOTICES.md). Allow opt-in official download, private local retention until withdrawal, integrity and structural checks, group indexing and local offline evaluation only. Hold publication, redistribution, training, generation conditioning and teaching separately for every source. No model, executable, audio, private communication or other media acquisition. Preserve upstream notices and cite authors. Treat all dialogue, entities, worker annotations and names as potentially sensitive. No consent for contact, speaker identification or unrestricted display inferred. Quarantine from solver access pending a study-specific privacy, contamination and split review. Recheck if revision, licence, purpose, audience or upstream availability changes.

* [MASSIVE 1.1](https://huggingface.co/datasets/AmazonScience/massive/tree/ff6bd8e4b27c3543e4f8fe2108f32bb95a6f8740), FitzGerald et al., Amazon and affiliates. [Amazon notice](https://github.com/alexa/massive/blob/main/NOTICE.md) and [SLURP text](https://github.com/pswietojanski/slurp#license), Bastianelli et al., both [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). English source and crowd localisations into German and Spanish. Original SLURP id groups translations. Official archive contains other locales, store privately and index only en-US, de-DE and es-ES. Exclude separately licensed SLURP audio.
* [Taskmaster-1](https://github.com/google-research-datasets/Taskmaster/blob/d92cb6af3005f1dc09c39e75e7daf4a04905e00b/TM-1-2019/README.md), Bill Byrne, Karthik Krishnamoorthi, Chinnadhurai Sankar, Arvind Neelakantan, Amit Dubey, Kyu-Young Kim and Andy Cedilnik, Google LLC. [Taskmaster-4](https://github.com/google-research-datasets/Taskmaster/blob/d92cb6af3005f1dc09c39e75e7daf4a04905e00b/TM-4-2024/README.md), Bill Byrne and Saravanan Ganesh, Google LLC, cite PERL. Each release explicitly grants [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Separate single-worker scripts and human Wizard-of-Oz transcripts. TM4 coffee self-dialogues only, reward material excluded.
* [SGD and SGD-X](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/blob/e852981ae34990f4358979625854259302feaa78/README.md), Rastogi et al. and Lee et al., Google Research. [CC BY-SA 4.0](https://github.com/google-research-datasets/dstc8-schema-guided-dialogue/blob/e852981ae34990f4358979625854259302feaa78/LICENSE.txt). Preserve attribution, changes and share-alike for any separately authorised sharing. Simulator outlines and paid human paraphrasing. Five crowdsourced schema variants, no additional conversations. No execution of upstream scripts or accessing real services.
* GSM8K reuses [B1 approval](../THIRD_PARTY_NOTICES.md), OpenAI 2021, MIT at 3101c7d5072418e28b9008a6636bde82a006892c. Keep full notice and solutions evaluator-only. Human problem writers. Existing retirement ledger applies. No new independent sample claim.

Original adapter MPL 2.0 and documentation CC BY 4.0. No grants over third-party content. Metadata checks and limited format probes permitted, full downloads left to the operator.


## School use addendum

2 January 2027, Codex review for prospective B2.3 and L5D.2 use. These are
project decisions for the exact versions and credits above and the
[acquisition pins](external-pins.json). They do not change prior studies
or confer a licence on a resulting corpus or model. Historical evaluation
conditions still apply. No public text enters the [generation pilot](b23.md).

| Input | Local evaluation | Private local fitting | Generation from source | Redistribution and teaching |
| --- | --- | --- | --- | --- |
| MASSIVE 1.1 en-US, de-DE, es-ES text, CC BY 4.0 | Allowed, intents and slots | Conditional, training split only, group all translations by source ID | Hold | Hold |
| Taskmaster-1 text, CC BY 4.0 | Allowed, report spoken and scripted separately | Conditional, separate dialogue groups, remove personal details | Hold | Hold |
| Taskmaster-4 coffee scripts, CC BY 4.0 | Allowed, scripted turns | Conditional, separate by dialogue and related prompts, exclude reward files | Hold | Hold |
| SGD and SGD-X, CC BY-SA 4.0 | Allowed, supported state changes only | Conditional, isolated training split with schema variants grouped and ShareAlike lineage preserved | Hold | Hold |
| GSM8K MIT pin | Allowed for arithmetic | Hold for this language study, preserve B1 retirement and solution isolation | Hold | Hold |
| Qwen2.5 Coder 7B Q4_K_M, [Apache 2.0](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/main/LICENSE) | Allowed as local generator, disclose shared authorship | Conditional for screened original outputs only | Allowed on original school prompts | Hold |
| Gemma 3 4B Q4_K_M, [Gemma terms](https://gemma.ai/resources/terms/) | Allowed for separate model challenge development under applicable terms and use policy | Hold pending specific derivative assessment, including synthetic training | Allowed on original school prompts only | Hold |
| B2.1, private conversations, other checkpoints and new hardware deployments | Hold for this pilot | Hold | Hold | Hold |

For public data, apply the [experiment procedure](experiment-licensing.md)
before use. Reconcile the actual import and source notices, verify digests
and access terms, check privacy and withdrawal handling, record transformations
and freeze disjoint training, development and assessment families before fitting.
Use only fields whose meaning can be mapped and reviewed. Exclude audio.
Retain attribution, change statements and applicable licence copies.
CC BY permits adaptation. CC BY-SA also requires ShareAlike for shared
adaptations. Keep any release of transformed data or weights pending its
own review. No redistribution or unrestricted reuse follows from local approval.

For models, match [E4.2 digests](e42-models.json), preserve applicable terms,
exclude external prompts, inspect outputs for identifying or copied material
and verify meaning independently before any fitting. Keep Gemma generations
isolated from training. Neither model can certify its own labels. Recheck
any changed version, terms, purpose or audience. Raw prompts, generated
text, identifiers, logs and weights stay local until withdrawal or retirement
under the approved retention plan. On withdrawal restrict affected derivatives.
