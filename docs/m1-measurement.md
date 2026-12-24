# M1 measurement record

Observed on 2026-12-24 using the M1 working tree based on commit `b9a5933688bb9dc71db5f9b749000e1e49b9d553` (the implementation was uncommitted at measurement time). Reproduce from a checkout containing this record:

```sh
cargo build --release
target/release/ami bench --iterations 100000
```

On Windows, use `target/release/ami.exe`. This run used Rust 1.100.1 (20ddd0171, LLVM 23.1.5), x86_64-pc-windows-msvc, the default optimized release profile, Windows NT 10.0.26300, and an Intel Core Ultra 9 275HX. Power settings were not recorded. Dependencies are pinned in Cargo.lock. No dataset or model was used.

The sequence is `a = (i*37 mod 36000)/100` degrees and `b = (i*73 mod 10000)/10000` turns, starting at i=0 in each batch. Each path warms for 1,000 pairs. Five batches of 100,000 pairs are timed, rotating the path order each batch. All paths construct owned requests in the timed region and consume a checksum; JSON, file I/O, and process startup are excluded. All checksums agreed: 8998188.991999999 degrees summed over a batch. Numbers are observed nanoseconds per pair, not targets:

| Path | Batch results in execution order for that path (ns/pair) | Median | Range |
| --- | --- | ---: | ---: |
| Inline | 485.319, 311.035, 264.625, 266.629, 375.836 | 311.035 | 264.625–485.319 |
| Reused plan | 1000.630, 895.236, 774.579, 804.047, 738.951 | 804.047 | 738.951–1000.630 |
| Planning and execution | 1293.762, 1684.445, 1694.019, 1925.702, 2026.936 | 1694.019 | 1293.762–2026.936 |

The largest median was planning plus execution. The variable results and common request construction mean this does not identify an individual bottleneck. A profile and repeatable end-to-end improvement on representative workloads would justify changing the design; these measurements alone do not. Energy is `null`: no meter was available. CPU memory and power settings were not measured.

One illustrative PowerShell `Measure-Command { target/release/ami.exe run fixtures/converted.json | Out-Null }` took 15.5576 ms. It includes process launch, file reading, JSON parsing and serialization, the engine, and PowerShell pipeline overhead; it is one sample, not a latency distribution.
