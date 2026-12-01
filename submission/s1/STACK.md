# Section 1 · Stack & Environment

- **OS / Machine:** Windows 11 · AMD64 · 16 CPU threads
- **GPU:** NVIDIA GeForce RTX 3050 Ti Laptop GPU (4096 MiB VRAM, Compute Capability 8.6, Driver 610.62)
- **Runtime:** Python 3.12.10 · PyTorch `2.11.0+cu128` · CUDA 12.8 · cuDNN 91900

## Baseline vs Optimised (S1)

| Metric | Value | Source |
| --- | --- | --- |
| Throughput (`X_gpu_img_s`) | `12517.96` img/s | `results/s1.json` (`bench_train-b128.json`, batch=256) |
| Latency p50 | `15.79` ms | `results/s1.json` |
| Latency p95 | `16.69` ms | `results/s1.json` |
| Cold start (`T_cold_s`) | `0.252` s (`0.25` s) | `results/s1.json` |
