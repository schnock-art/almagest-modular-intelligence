# B1 | External compatibility before retention

[Registration](b1-r1-protocol.md) at f41e2ab, [frozen aggregate results](b1-baseline.json) at a9cf0af before the memory implementation. The scorer is a local Python reference adapter invoked through the release CLI. No benchmark loaded an R1 store. A fresh receiver sees only the current structured arguments. A supplied program is privileged input.

## Acquisition and provenance

Terms checked 27 December 2026. Registry v1 pins HTTPS sources, offsets, lengths and local SHA256 values in [b1_registry.py](../experiments/b1_registry.py). These are reproducibility pins from initial downloads, not publisher signatures. Only these four releases have enabled local evaluation. Keep redistribution, training, challenge submission and third-party content review separate. The registry lists other [candidates](benchmarks.md) on hold. No credentials or gated access. No data or selected IDs committed.

| Release and terms | Local files | Scope |
|---|---:|---|
| [CLEVR v1.0](https://cs.stanford.edu/people/jcjohns/clevr/) Facebook 2017, Johnson et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 89,363,837 B | Image-free archive including notices. Joined scenes and supplied programs by validation image, selected groups and computed aggregates. |
| [GSM8K](https://huggingface.co/datasets/openai/gsm8k) OpenAI 2021, [MIT](https://github.com/openai/grade-school-math/blob/3101c7d5072418e28b9008a6636bde82a006892c/LICENSE) | 4,917,006 B | Original train/test JSONL and notice. Local evaluator parses tagged arithmetic only. |
| [DocLayNet 1.0.0](https://github.com/DS4SD/DocLayNet) IBM, [data card](https://huggingface.co/datasets/docling-project/DocLayNet), [CDLA Permissive 1.0](https://cdla.io/permissive-1-0/) | 14,234,320 B | COCO val and test compressed member ranges of core ZIP, no page images or extracted content published. |
| [SCAN](https://github.com/brendenlake/SCAN) Lake and Baroni, [Facebook BSD notice](https://github.com/brendenlake/SCAN/blob/c4b756cbc010d75c912f16c42c8f15dc6b7e6c8f/LICENSE) | 4,112,706 B | Original add-primitive jump training and test command files and licence. |

The first discovery pass also read the DocLayNet archive tail and about 13 MB of directory metadata. Its two annotation transfers took 3.43 and 3.89 s in separate requests. Other initial transfers were concurrent and lack isolated timing. Acquisition time is unavailable for those files. Cached download_ms=0 means no transfer. Prepare measures local reads and integrity checks separately. Subsequent online acquisition times actual requests. Reject changed bytes or ignored range responses. CLEVR inflates its validation objects in memory, so provision several GB. A smaller tier reduces scoring work, not full archive decoding.

## Milestone evidence

| Scope | Groups | Items | Outcome |
|---|---:|---:|---|
| CLEVR scene + program | 192 images | 1,920 questions | 1,920 correct, zero wrong, zero abstentions |
| GSM8K text | 192 stories | 192 questions | 192 unsupported |
| DocLayNet detection | 192 documents | 4,902 pages | 4,902 unsupported |
| SCAN interpretation | 192 commands | 192 sequences | 192 unsupported |

No independent interpretation or discovered compositions. CLEVR arms B (scene + text), C (pixels + program) and D (pixels + text) each lack capability for all 1,920 questions. A uses supplied object attributes, relation lists, filters, set operations, counting and comparison. The interpreter accepts no answer argument. All 960 regression programs also matched. There is no claim of learning, general visual QA or template transfer.

The GSM8K oracle-only audit found 625 tagged expressions, with 194 additions, 267 multiplications, 124 subtractions and 118 divisions including multi-operation expressions. All agreed as rational values and fit signed 64-bit numerator/denominator pairs. This does not check every untagged step, certify all intermediates or solve any raw text problem. Numeric literals go through Python AST decimal spelling. No arbitrary expression execution.

DocLayNet had 65,274 positive rectangles within their page bounds of 65,346 supplied boxes. The other 72 failed strict bounds. No clipping. Some negative origins were visible in development. The adapter counted 572,805 directed vertical precedence pairs. Pixel frames are page-local, floating box edges require an explicit convention before M4 integer crop use. A page and a source document give a containment hierarchy, not reading order or section structure. SCAN preserves the upstream split and has no hand-written command parser.

Development 24 and regression 96 groups are nested. Milestone 192 groups remain disjoint by image, normalised story, document name or command, seed 91201. Source grammar and templates can recur. The releases do not expose a reliable universal template identity. No information travels between groups and no transfer claim is valid from this split. Future R2 must hold out explicit template families before tuning. Results are descriptive censuses of selected groups, weighted by items, with no leaderboard inference. Full means all eligible groups of the selected split after duplicate exclusion and may include prior CLEVR panels. Use only explicitly. Retire a milestone panel once consulted.

## Commands

Build with cargo build --release and use the [M4 Python environment](m4.md) or set AMI_PYTHON. B1 uses only Python standard libraries. Substitute gsm8k, doclaynet or scan for clevr.

~~~powershell
target/release/ami bench list
target/release/ami bench inspect clevr
target/release/ami bench prepare clevr --download
target/release/ami bench prepare clevr
target/release/ami bench sample clevr dev
target/release/ami bench run clevr regression
target/release/ami bench run clevr milestone
target/release/ami bench review clevr milestone
~~~

Initial acquisition used direct publisher downloads and byte ranges to establish the pins. Ran the offline adapters for all four development, regression and milestone panels. Also checked list, inspect, offline prepare, sample and review. No full-tier scoring. Manifests in target/b1/v1 freeze release, split, hashes, seed, selected group digests and scorer. The summary under each tier is the latest run. Copy aggregates before remeasurement. The initial registry version estimates CPU and RAM, with observed local phase times in the aggregate JSON. Unavailable stages have no timing and no accuracy denominator of their own.
