# Almagest licensing

The grants below cover only rights that the respective contributors hold and can grant. They apply to original project material in revisions carrying this policy. Respect more specific notices and upstream rights wherever they occur, including within mixed files. A filename alone cannot clear third-party content.

## What can I reuse?

| Material | Terms | Examples |
|---|---|---|
| Original software and build logic | [Mozilla Public License 2.0](LICENSE) | Rust, Python, build scripts, tests, executable examples, code snippets and original machine-readable test fixtures under `fixtures/` |
| Original project writing and explanatory diagrams | [Creative Commons Attribution 4.0 International](LICENSES/CC-BY-4.0.txt) | README, agent instructions, reports, scientific protocols, architecture and roadmap prose |
| Original experimental data released by AMI | [CC0 1.0 Universal](LICENSES/CC0-1.0.txt) | AMI's own measurements, synthetic observations and aggregate results in research JSON, CSV and tables, excluding underlying source material |
| Original Nodian artwork released in this repository | [CC0 1.0 Universal](LICENSES/CC0-1.0.txt) | Original SVG works and their original raster previews in the galleries under `docs/`, to the extent rights exist |
| External material | [Upstream terms](THIRD_PARTY_NOTICES.md) | Dependencies, licence texts, notices, models, weights, benchmark records, source images and third-party portions of adapted material |

For example, the prose of an exhibition review is CC BY, its original Nodian artwork is CC0 and the generator is MPL. Quoted research subjects, third-party examples, fonts and source records are excluded from these project grants. An experiment involving external data does not convert that data to CC0. Local caches, private recordings and unpublished outputs are outside this release. Check separate permission before publishing personal information.

## Software notice

The following notice applies to the software identified above, including files whose headers are preserved for experimental reproducibility.

> This Source Code Form is subject to the terms of the Mozilla Public
> License, v. 2.0. If a copy of the MPL was not distributed with this
> file, You can obtain one at https://mozilla.org/MPL/2.0/.

Use `SPDX-License-Identifier: MPL-2.0` on new original source files where practical. Private modifications may remain private. When distributing covered software externally, preserve notices and make the covered source, including modifications, available to recipients under MPL 2.0. Tell binary recipients how to obtain that source. Separately authored files containing no covered code may use different terms in a larger work. Contributing changes upstream is welcome and voluntary.

The licence includes a limited contributor patent grant and termination provisions. See sections 1.11, 2 and 5 of the [licence](LICENSE) and [Mozilla's FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/). The project does not promise clearance of third-party patents.

## Attribution and release

For CC BY material, credit the identified authors, preserve supplied attribution and notices, link the source and [licence](https://creativecommons.org/licenses/by/4.0/) and indicate changes. For example, “Adapted from Almagest Modular Intelligence contributors, [research roadmap](https://github.com/schnock-art/almagest-modular-intelligence/blob/main/docs/research.md), CC BY 4.0, abridged.” Prefer a revision permalink for reproducibility. [Citations](CITATION.cff) for CC0 material are appreciated and optional.

Follow the [experiment procedure](docs/experiment-licensing.md) before sharing new material. Include applicable terms and notices with standalone exports. Preserve the provenance of excluded components. Permission to reuse software does not authorise access to a host, private observations or another instance's resources.

Licence text sources are the [SPDX licence list snapshot](https://github.com/spdx/license-list-data/tree/67703f3a37fea2bb626dd88c4ac8adb7f8113209/text) for MPL-2.0, CC-BY-4.0 and CC0-1.0.
