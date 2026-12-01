# Section 2 · Concurrency, Scaling & Autoscaling Findings

## 1. Dự đoán vs Số đo thực tế (`n_workers = 8`)

| Workload | Mode | Dự đoán | Thực tế (Speed-up) | Thời gian (s) | Giải thích sai lệch |
| --- | --- | --- | --- | --- | --- |
| `w1` (Python thuần) | `threads` | `0.9x` | `0.97x` | `2.700` | Đúng: GIL khóa toàn bộ, thêm overhead chuyển ngữ cảnh. |
| `w1` (Python thuần) | `processes` | `6.5x` | **`2.88x`** | `0.914` | **Đoán sai:** Trên Windows, `spawn` tạo 8 process mới + pickle dữ liệu tốn nhiều thời gian, kéo speed-up xuống `2.88x`. |
| `w1` (Python thuần) | `async` | `0.9x` | `1.01x` | `2.590` | Đúng: event loop 1 luồng không song song hóa được CPU. |
| `w2` (`sha256` C) | `threads` | `6.0x` | `5.03x` | `0.396` | Gần đúng: `hashlib` nhả GIL trong C nên scale tốt. |
| `w2` (`sha256` C) | `processes` | `6.5x` | **`2.57x`** | `0.776` | **Đoán sai:** Chi phí `spawn` + truyền buffer qua IPC trên Windows làm chậm hơn hẳn `threads` (`0.396 s`). |
| `w2` (`sha256` C) | `async` | `1.0x` | `0.96x` | `2.077` | Đúng: tác vụ CPU vẫn chạy tuần tự. |
| `w3` (I/O-bound) | `threads` | `7.5x` | `7.99x` | `0.856` | Đúng: chồng lấp thời gian chờ I/O gần tuyến tính. |
| `w3` (I/O-bound) | `processes` | `7.0x` | **`5.49x`** | `1.245` | **Đoán sai:** Chi phí `spawn` 8 process làm tổng thời gian cao hơn `threads` và `async`. |
| `w3` (I/O-bound) | `async` | `7.8x` | `7.38x` | `0.926` | Đúng: coroutine chồng lấp I/O hiệu quả. |

*(Baseline sequential: `w1 = 2.628 s`, `w2 = 1.994 s`, `w3 = 6.836 s`.)*

## 2. Scaling & Định luật Amdahl (`w1/processes`)

| Workers (`n`) | Thời gian (s) | Speed-up $S(n)$ | Fit $s = \frac{1/S(n) - 1/n}{1 - 1/n}$ |
| --- | --- | --- | --- |
| `1` | `2.545` | `1.00x` | — |
| `2` | `1.433` | `1.78x` | **`s ≈ 0.12`** |
| `4` | `0.996` | `2.56x` | **`s ≈ 0.19`** |
| `8` | `0.929` | `2.74x` | **`s ≈ 0.274`** |

- **Nhận xét quan trọng:** Phần tuần tự $s$ **không cố định mà tăng theo $n$** (`0.12 → 0.19 → 0.274`), vì chi phí `spawn` process và `pickle` dữ liệu trên Windows tăng tỷ lệ thuận với số lượng worker.

## 3. So sánh 2 chính sách Autoscaling

| Policy | p95 Wait (s) | Tổng chi phí (worker-giây) | Đánh giá |
| --- | --- | --- | --- |
| **Policy CPU** | `169` s | `253` worker-s | Scale phản ứng chậm theo CPU nên hàng đợi ứ đọng nặng khi có burst (`p95 = 169 s`). |
| **Policy Queue** (xả 2 s, giữ 10 s) | `1` s | `445` worker-s | Scale chủ động theo độ sâu hàng đợi; giảm `p95 wait` **169 lần** (`1 s`), đổi lại tốn thêm ~1.76x worker-giây. |
