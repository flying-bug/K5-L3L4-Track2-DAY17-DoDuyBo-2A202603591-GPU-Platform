# Section 3 · Architecture Design: Day 16 Cloud Chatbot

## 1. Overview
The Day 16 Chatbot is split into two tiers:
1. **`api-gateway` (I/O-bound):** FastAPI service handling `/healthz`, `/version`, `/chat`, and request validation. Uses async I/O (validated in S2 where async/threads achieved ~7.4–8.0x speed-up on `w3`).
2. **`llm-worker` (GPU-bound):** Dedicated inference tier running quantized/batched model inference on T4 GPUs.

## 2. Capacity & Scaling Rationale
- **Peak load:** `20` req/s (`peak_to_avg = 4`), `SLO p95 = 1200 ms`.
- **Queue-based autoscaling:** Based on S2 findings, CPU-based scaling lags during bursts (`p95 wait = 169 s`), whereas queue-depth scaling keeps `p95 wait = 1 s`. Therefore `llm-worker` scales on `queue_depth` from `1` to `3` replicas (`ceil(20 / (10 * 0.7)) = 3`).
- **Cold start:** Keeping 1 warm replica avoids cold-start spikes (`T_cold_s = 0.25 s` in S1).
