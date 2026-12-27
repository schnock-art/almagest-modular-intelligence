# E4.2 hardware and placement record

Snapshot for run 2 on Windows 11 build 26300, balanced power plan. Intel Core Ultra 9 275HX, 24 cores / 24 logical processors, SSE4.2, AVX2, FMA3 and AVX VNNI, no AVX512. RAM 33,738,096,640 bytes with about 13.1 GB available during inventory. Intel Graphics driver 32.0.101.6629 and Intel AI Boost present, neither used as an inference target. NVIDIA RTX 5080 Laptop, Blackwell compute 12.0, 16,303 MiB dedicated, initially 14,293 MiB free. Driver 616.87, CUDA driver capability 13.4, nvcc 13.0.88. Power limit reported N/A. No process-level shared GPU memory, paging or whole-system power measurement.

[Inventory](e42-models.json) preserves Ollama tags, revisions by digest, capabilities, architecture, parameter counts, quantisation, context and size. Ollama 0.40.15 uses its own local llama server. Separate llama-cli 6962 (230d1169e) detected Vulkan on both adapters. No torch, ONNX Runtime or llama_cpp in the pinned M4 interpreter. Holding runtime constant avoids another backend variable. No claim of global optimality. Existing Llama 3.1 8B duplicates the upper size band. Nemotron 30B exceeds dedicated memory. Neither was benchmarked.

| Model | Actual GPU layers | Encoder | Loaded GPU MB | Peak device utilisation | Minimum free GB |
| --- | ---: | --- | ---: | ---: | ---: |
| Gemma 3 4B Q4_K_M | 35/35 | CUDA0 | 2882 | 100% | 10.83 |
| Xiaomi OCR BF16 | 26/26 | CUDA0 | 1784 | 72% | 12.69 |
| Qwen2.5 Coder 7B Q4_K_M | 29/29 | text | 4755 | 96% | 9.94 |
| Qwen2.5 Coder 0.5B Q4_K_M | 25/25 | text | 484 | 74% | 14.16 |

Server logs show full tensor offload and CLIP backend. Every warm observation has the expected model digest and placement. CPU Gemma and small Qwen used -ngl 0 and zero loaded VRAM, with CPU CLIP for Gemma. Background GPU work continued. No observed fallback. NVML utilisation, free memory, power and temperature are device-wide, loaded sizes from Ollama are estimates. Peak observed temperature 80 C. Reason masks 4 and 1024 occurred, so unrestricted boost cannot be assumed. No exclusive device reservation, CPU affinity tuning or power changes.

Existing [Gemma terms](https://ai.google.dev/gemma/terms) and [Qwen 7B licence](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct/blob/main/LICENSE) apply. Only the public [0.5B tag](https://ollama.com/library/qwen2.5-coder:0.5b) was added (397,821,516 bytes, Apache metadata). [Xiaomi upstream](https://huggingface.co/xiaomi-research/Xiaomi-OCR-0/tree/main) lists Apache terms. The installed third-party conversion lacks local licence metadata. Its provenance and redistribution rights remain unverified. Local evaluation only. No weights, observations or prompts distributed.

## Development record

Historical E4 measured two CPU pairs around 89 seconds. M4 limits OpenMP teams to one for OCR. Server logs showed team size one even with 6 or 12 requested. Inherited runs took 90.519 and 89.452 s. Removing OMP_THREAD_LIMIT only in the server child yielded 17.455 and 12.046 s respectively on corresponding synthetic panels. The comparison across thread counts changes the digits. No CPU tuning claim beyond these probes.

Initial GPU verification under inherited settings gave first and second seconds of 48.42 / 0.539 Gemma, 4.744 / 0.151 Xiaomi and 22.405 / 0.060 Qwen 7B. First launch can include runtime initialization. In the clean staged pilot, immediate identical warm requests took 148, 97, 162 and 53 ms respectively for Gemma, Xiaomi, 7B and 0.5B, versus 168 ms CPU small Qwen. This cache-friendly workload understates fresh costs. Gemma correctly transcribed -2.1 and 33.5 but answered true. Unconstrained small Qwen wrapped JSON in Markdown. Lowering context and batch to 2048/128 together with half resolution caused reloads and Xiaomi collapsed the row separator. Keep full resolution, automatic attention, 4096/512 and schema decoding. No isolated resolution effect, precision sweep, energy-optimal setting or direct KV attribution established.

For reconstruction use the pinned M4 Python from repository root with experiments/e42_verify.py, then import e42_cpu from experiments and call run(True) and run(False), then ami e42 pilot. Use a fresh workspace for development to avoid overwriting early diagnostics. The CLI hardware and verify views show this historical snapshot. The live run checks inventory and placement, and experiments/e42_audit.py verifies saved backend logs.
