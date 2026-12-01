# Section 1 · Stack & Environment

## 1. Chuỗi Stack (Hardware → Framework)

| Tầng | Thành phần thực tế trên máy |
| --- | --- |
| **Hardware (GPU)** | NVIDIA GeForce RTX 3050 Ti Laptop GPU (`sm_86` Ampere, 4096 MiB VRAM) |
| **GPU Driver** | NVIDIA Driver `610.62` |
| **CUDA Runtime** | CUDA `12.8` |
| **cuDNN** | cuDNN `91900` |
| **Framework** | Python `3.12.10` · PyTorch `2.11.0+cu128` |

## 2. Hai câu hỏi kiểm tra kiến thức Stack

1. **Wheel PyTorch build cho CUDA mới hơn mức driver hỗ trợ thì báo lỗi gì, ở tầng nào?**
   - Báo lỗi **`CUDA driver version is insufficient for CUDA runtime version`** (hoặc `RuntimeError` khi khởi tạo CUDA) ở tầng **CUDA Driver / CUDA Runtime API** ngay khi gọi `torch.cuda.is_available()` hoặc chuyển tensor lên GPU.
2. **Image chỉ build cho `sm_90` (Hopper) chạy trên GPU `sm_86` (Ampere) thì ra sao?**
   - Báo lỗi **`no kernel image is available for execution on the device`** (hoặc `CUDA error: no kernel image is available`) vì binary SASS/PTX trong image không có mã máy tương thích với kiến trúc `sm_86`.

## 3. Số đo S1 (`results/s1.json`)

- **Source:** `bench_train-b128.json`
- **Throughput (`X_gpu_img_s`):** `12,517.96` img/s (infer `batch=256`, `p50=15.79 ms`, `p95=16.69 ms`)
- **Cold start (`T_cold_s`):** `0.25` s (`0.252 s`)
