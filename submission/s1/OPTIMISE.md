# Section 1 · GPU Optimisation Notes

## Summary
- **GPU:** NVIDIA GeForce RTX 3050 Ti Laptop GPU (4 GB VRAM)
- **Best configuration:** `batch=256` (`bench_train-b128.json`), achieving **`12,517.96` img/s**, **p50 = `15.79` ms**, **p95 = `16.69` ms**, and **cold start `T_cold_s = 0.25` s**.

## Key Optimisations
1. **Batching (`batch=256`):** Amortizes kernel launch overhead and saturates Tensor Cores on Ampere (SM 8.6) without exceeding the 4 GB VRAM budget.
2. **CUDA / cuDNN:** Uses PyTorch `2.11.0+cu128` with cuDNN 91900 for fused convolution/matmul kernels.
3. **Warmup & Cold-Start Control:** Keeping model weights resident in VRAM reduces per-request overhead to ~16 ms p95, while cold start is `0.25` s.
