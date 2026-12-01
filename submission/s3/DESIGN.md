# Section 3 · Architecture Design: Day 16 Cloud Chatbot (Self-hosted vLLM)

## 1. Sơ đồ kiến trúc
```mermaid
flowchart LR
  U["Students (20 req/s peak)"] --> API["api-gateway (FastAPI, Deployment, I/O-bound)"]
  API --> Q["Request Queue (buffer λ·T_cold = 900 reqs)"]
  Q --> W["llm-worker (vLLM Qwen2.5-3B-Instruct, Deployment, T4 GPU)"]
  KEDA["KEDA (queue_depth)"] -. scales 1..3 .-> W
```

## 2. Lý do chọn Self-host vLLM & Tính toán VRAM
Thay vì gọi API ngoài, hệ thống tự host **`Qwen2.5-3B-Instruct` (FP16)** bằng **vLLM** trên GPU **NVIDIA T4 (16 GB VRAM)**:
- **VRAM = Weights + KV Cache + Overhead:**
  - Model weights (3B × 2 bytes FP16): **`6.0 GB`**
  - KV Cache (Qwen2.5-3B: 36 layers, 2 KV heads, `head_dim=128` → `~37 KB/token`; với 16 concurrent requests × 2048 tokens): **`~1.2 GB`**
  - CUDA context & PyTorch/vLLM activations: **`~2.0 GB`**
  - **Tổng:** **`~9.2 GB ≤ 16 GB`** (vừa khít 1 GPU T4).

## 3. Chọn GPU, Chia sẻ & Quota
- **GPU & Sharing:** `T4`, `1 GPU/replica`, **`dedicated`** (không dùng MPS/MIG vì KV cache của LLM cần băng thông bộ nhớ và VRAM ổn định, tránh nhiễu láng giềng).
- **Quota:** Tối thiểu `3` GPU T4 trong namespace (`replicas_peak = 3`).

## 4. Nút thắt, Cold Start & Autoscaling (dẫn số S1/S2)
- **Nút thắt:** Tầng `api-gateway` là I/O-bound (S2 cho thấy `async`/`threads` đạt `7.38x–7.99x` trên `w3`), không phải nút thắt. Nút thắt nằm ở `llm-worker` (GPU-bound).
- **Autoscaling:** S2 chứng minh **Policy CPU** bị trễ nặng khi có burst (`p95 wait = 169 s`), trong khi **Policy Queue** giữ `p95 wait = 1 s`. Do đó `llm-worker` scale theo `queue_depth`.
- **Cold start & Headroom:** Khác với ResNet-18 ở S1 (`T_cold_s = 0.25 s`), LLM phải nạp ~6 GB weights vào VRAM nên **`cold_start_s = 45 s`**. Với `λ = 20 req/s`, lượng request đến trong lúc cold start là `λ · T_cold = 20 × 45 = 900` requests — nếu để nằm trong hàng đợi 45s sẽ **vi phạm `SLO p95 = 1200 ms`**. Vì vậy, ý nghĩa của `λ · T_cold` là phải **bật sẵn replica dự phòng** (giữ headroom hoặc scale theo lịch trước giờ lab) để không phải chờ cold start khi burst xảy ra.

## 5. Failure Modes
1. **Burst traffic làm tăng queue depth:** Phát hiện qua `p95 wait > 1s` hoặc `queue_depth > 10` → KEDA scale `llm-worker` từ `1 → 3` replicas.
2. **Cold start 45s khi scale-out:** `readinessProbe` (`/health`) chặn traffic cho đến khi load xong weights; pre-warm/scale theo lịch trước giờ lab để không vi phạm SLO 1.2s.
3. **GPU OOM do context dài / tràn KV cache:** Phát hiện qua `CUDA OOM` trong log → giới hạn `max_model_len=2048` và `gpu_memory_utilization=0.85`.

## 6. Chi phí & Phương án rẻ hơn
- **Chi phí thực tế:** Peak chỉ diễn ra **2 giờ/ngày** (giờ lab), 22 giờ còn lại chạy 1 replica:
  - `gpu_hours_per_day_min = 24` (1 × 24h)
  - `gpu_hours_per_day_peak = 28` (1 × 22h + 3 × 2h)
  - Với `$0.526/h` (`g4dn.xlarge`), chi phí ngày peak là `28 × 0.526 = $14.73/ngày` (~`432,000` req/ngày với `peak_to_avg = 4`) → **`$0.034 / 1k requests`**.
- **Phương án rẻ hơn:** Dùng lượng tử hóa **4-bit AWQ** (~2 GB weights) kết hợp **time-slicing** hoặc chuyển sang gọi **API ngoài** (như bản gốc Day 16) để bỏ hoàn toàn chi phí GPU idle 22h/ngày.
