# Optional external text import

[Rights, credits and decisions](external-language.md) / [source pins](external-pins.json). Run in a separate PowerShell window from the checkout. Uses the existing M4 interpreter and the Python standard library. No Ollama, AMI solver or corpus worker is started. No new account or downloader required. No implicit acquisition on benchmark generation.

~~~powershell
.\scripts\acquire-external.ps1 -Collections massive,tm1,sgd,tm4,gsm8k -DryRun
.\scripts\acquire-external.ps1 -Collections massive,tm1,sgd
.\scripts\acquire-external.ps1 -Collections tm4,gsm8k
~~~

Use -Directory for a dedicated private disk folder outside all checkouts and AMI libraries. Default %LOCALAPPDATA%\Almagest\ExternalLanguage. Plan for about 796 MB source material plus indexes, temporary space and memory for parsing JSON. Allow 2 GB free disk. Repeat the same command to resume verified files. A source error returns a failure after trying other requested collections. No deletion or repair of mismatched source files. Investigate the failed pin before using a new folder. Do not run simultaneous imports to the same destination. -Offline requires existing verified files or for GSM8K the pinned B1 cache.

~~~powershell
.\scripts\acquire-external.ps1 -Collections massive,sgd -Offline -Split dev -Groups 100 -Seed 5522
~~~

Split and group arguments control the optional private sample file only. All source files are verified and indexed. Default zero groups means no sample. Sample up to N eligible groups ordered by a deterministic digest of seed and lineage. An absent split yields zero. Review local split counts. Never substitute a different partition. A published train split confers no AMI training permission.

Each collection has an independent manifest with retained source URL, byte size, upstream check, locally calculated SHA-256 and purpose limits. GitHub file checks use pinned Git blob IDs including the blob header. MASSIVE uses [Amazon's archive](https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz), 40,251,390 bytes, reconstructing the upstream multipart ETag from parts 17,179,870 + 17,179,870 + 5,891,650 bytes. This is an integrity comparison, not a signed release or independent upstream SHA-256. B1 MIT notice and train/test use existing SHA-256 pins. Keep downloaded notices and copied attribution review with originals. No extracted scripts, no tar writes and no execution of third-party code.

**Index contract**. index.sqlite3 is published after validation. Members retain published part, private lineage digest, locale, creation method, file and source position. For dialogue arrays positions are zero-based indices into the original JSON. JSONL uses one-based lines. MASSIVE file points into the archive by locale basename. Keep raw annotations, worker metadata and solutions restricted. No answers, text or source IDs are needed for sample selection. Use external_language.pointers with an explicit split and sampled group. It rejects cross-split and quarantined lookups. This is logical isolation within a trusted local evaluator. Filesystem access to the underlying archives bypasses the interface. Do not mount these directories in a solver or expose any source material to inference.

* MASSIVE groups all three parallel texts by original id. Fail on incomplete or split-inconsistent triples. Exclude other languages from the index. Locale rows are matched observations.
* TM1 uses the published CSV memberships for self-dialogues. Two-person transcripts remain unassigned. TM4 indexes coffee dialogues only, unassigned. Do not infer a test set. Preserve full conversations and review scenario overlap before new splits.
* SGD keys use split-local dialogue IDs. SGD-X travels with SGD under the sgd selector. The schemas and correspondence tables map base services, slots and intents to five variants by published order. No rewritten labels or duplicated examples. Check service and domain overlap before evaluation.
* GSM8K keeps the B1 number-normalised problem groups. Retired questions remain retired, even under a new sample seed. No evidence of novelty from import.

The terminal counts show partition, source method, locale, rows and distinct lineages. No synthetic AMI or model-authored population enters these numbers. Exclude any cross-partition shared lineage from sampling. Check near duplicates, privacy and previously consulted groups separately before study admission. On withdrawal stop use and restrict or remove the whole affected collection and all private samples under the applicable retention decision. No onward transfer.

## Preparation review

2026-12-31. Read upstream notices and metadata, inspected bounded format prefixes locally and pinned public file trees. Exercised integrity failure, missing offline sources, parallel grouping, split isolation, schema linkage and conversation handling with synthetic fixtures. Temporary offline validation against B1's existing GSM8K yielded 7,473 train rows in 7,472 groups and 1,319 test rows in 1,319 groups. No solver evaluation. Full Amazon and Google corpus imports remain operator-run and unverified end to end. Reconcile the first real import against its release before approving scientific use. Original code MPL 2.0, documentation CC BY 4.0. No external payload, identifying sample or model is included in Git.
