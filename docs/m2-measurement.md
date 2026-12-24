# M2 measurement record

**M2.1 review:** the historical timing loop repeats the first `batch_size` observations, so small and large batches do not cover comparable distributions. The results remain as originally recorded; use the [M2.1 measurement](m2.1-measurement.md) for full-domain, rotated comparisons.

Measured 2026-12-24 on the M2 working tree based on `6c06f824c27325c0400e7053f0665dcae3730ed8`. Reproduce from a checkout containing M2:

```sh
cargo build --release
target/release/m2-bench
target/release/m2-bench --allocations
target/release/m2-bench --producer linear_table.v1
target/release/m2-bench --producer relu_piecewise.v1
target/release/m2-bench --producer indexed_piecewise.v1
target/release/ami bench --iterations 100000
```

On Windows append `.exe`. Hardware was Intel Core Ultra 9 275HX, Windows NT 10.0.26300, Balanced power scheme; power source and frequency were not recorded. Compiler was Rust 1.100.1 (20ddd0171), LLVM 23.1.5, x86_64-pc-windows-msvc, default optimized release profile; dependencies are pinned by Cargo.lock. No energy meter was available, so energy is `null`. Process peak memory was not measured and is `null`.

Each timed comparison uses one selected producer for both channels, the arithmetic solver and a 10-degree threshold. Inputs are preconstructed using `t=((i*73 mod 100000)+0.37)*16/100000`, with a fixed nonempty ID. The independent direct evaluators compute the same sampled or analytical values, distance and threshold decision but do not perform AMI validation, build metadata or write a result buffer; they also select the algorithm by its ID at runtime. The scalar path performs full plan validation per observation; the batch path validates once per call, writes caller-owned outputs and then reads them for the checksum. Setup and JSON are excluded. Each path is warmed by the allocation pass, then timed in fixed direct/scalar/batch order for five samples, with `max(1, floor(100000/batch_size))` repetitions per sample. The benchmark checks each path's repeated checksums and compares numerical results and decisions to the direct path. Values below are median ns/observation with ranges across samples; throughput is `1e9/median` observations/s.

| Batch size | Direct median [range] | Scalar median [range] | Batch median [range] | Batch throughput/s |
| ---: | --- | --- | --- | ---: |
| 1 | 16.29 [15.75, 19.03] | 114.45 [110.24, 114.83] | 119.96 [118.37, 120.46] | 8,336,112 |
| 8 | 16.69 [16.68, 16.74] | 116.36 [114.73, 117.81] | 50.46 [50.25, 53.05] | 19,819,248 |
| 64 | 16.63 [16.63, 17.55] | 114.33 [114.15, 117.99] | 40.53 [40.47, 40.79] | 24,673,100 |
| 256 | 18.09 [18.06, 18.12] | 115.66 [115.02, 115.72] | 41.06 [41.01, 42.35] | 24,354,784 |
| 1,024 | 20.32 [20.09, 20.33] | 115.83 [114.48, 117.55] | 41.97 [41.94, 42.03] | 23,827,664 |
| 16,384 | 21.03 [21.01, 21.11] | 116.56 [116.14, 116.78] | 43.55 [43.38, 44.20] | 22,961,786 |
| 100,000 | 21.07 [21.05, 21.27] | 116.64 [116.48, 119.94] | 49.80 [49.12, 51.73] | 20,081,531 |

The same measurements for the other producers are shown below as median ns/observation in direct / scalar / batch order. The executable reports the ranges and throughput for each path.

| Batch size | Table | ReLU | Indexed |
| ---: | --- | --- | --- |
| 1 | 14.30 / 78.77 / 82.28 | 32.53 / 78.61 / 85.58 | 20.34 / 81.60 / 86.84 |
| 8 | 12.84 / 77.83 / 44.77 | 32.52 / 81.11 / 41.85 | 17.94 / 81.28 / 40.26 |
| 64 | 12.86 / 77.50 / 39.61 | 32.51 / 81.90 / 36.12 | 17.96 / 80.75 / 33.78 |
| 256 | 12.85 / 79.39 / 39.44 | 32.30 / 78.77 / 35.83 | 17.90 / 80.84 / 33.56 |
| 1,024 | 13.04 / 79.91 / 39.20 | 32.51 / 82.05 / 35.94 | 17.95 / 80.07 / 33.59 |
| 16,384 | 13.69 / 78.12 / 41.07 | 34.16 / 80.39 / 38.81 | 19.80 / 80.98 / 36.81 |
| 100,000 | 13.74 / 80.70 / 50.01 | 34.14 / 81.11 / 45.46 | 19.81 / 87.91 / 49.35 |

Planning averaged 91.32 ns/plan for analytic, 63.23 for table, 64.51 for ReLU and 65.70 for indexed, each over one loop of 10,000 plans, excluding config and registry construction. Separate allocator-counting runs with each `--producer` and `--allocations` measured **zero allocations and zero allocated bytes** in direct, scalar and batch execution for every listed size after inputs, plan, registry and output buffer were constructed. The counter uses Rust's global allocator and counts successful allocation/reallocation requests while enabled; it does not include setup, output buffer memory, process peak RSS, OS or non-Rust allocator activity. Errors may allocate in other interfaces. This is a scoped observation, not a claim about complete application memory.

On the 100,000 off-knot observations, comparison to the analytical direct reference produced:

| Producer | Maximum distance error, degrees | Maximum distance disagreement with table, degrees | Correct decided / decided | Abstentions |
| --- | ---: | ---: | ---: | ---: |
| Analytical | 1.28e-13 | 2.399 | 100000 / 100000 | 0 |
| Table | 2.399 | 0 | 96438 / 96438 | 3562 |
| ReLU | 2.399 | 2.28e-13 | 96438 / 96438 | 3562 |
| Indexed | 2.399 | 8.53e-14 | 96438 / 96438 | 3562 |

All 100,000 attempts per producer completed. Sampled maxima do not certify the numerical allowance or error bound; the analytic interpolation argument and its limits are in [M2](m2.md). This is one synthetic family and one threshold, not evidence of general model performance. Fixed path order, shared machine activity, and the limited samples constrain interpretation. The direct path does less contract work and is not a drop-in validated replacement. The M1.1 benchmark remains available, but its workload differs and its earlier results should not be treated as a direct M2 baseline.

Before M3, reproduce on additional machines and task families, establish a defensible numerical-error budget or explicit unknown-uncertainty policy, add independent producers and a third reuse task, and compare any learned route against the analytic and indexed baselines with frozen endpoints, held-out cases and negative controls described in the [roadmap](research.md).
