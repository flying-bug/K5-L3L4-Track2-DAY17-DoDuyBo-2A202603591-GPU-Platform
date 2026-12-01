# Bonus · cách chạy và file kết quả

Chạy tại root repo. Mỗi script ghi JSON vào `results/bonus/`.

| Bonus | Lệnh | Kết quả |
|---|---|---|
| gloo all-reduce vs ring (+2) | `python -m submission.bonus.allreduce_gloo` (đổi thứ tự N: `NS=4,3,2`) | `allreduce_gloo_run1_order234.json`, `allreduce_gloo_run2_order432.json` |
| Python 3.14t (+1) | `python -m submission.bonus.w1_freethreaded` rồi chạy lại bằng `python3.14t` | `w1_py312.json`, `w1_py314t.json`, `w1_py314t_run1.json` (lượt đầu, bị nhiễu) |
| Verification ladder GPU local (+1) | `python -m submission.bonus.verify_ladder` | `verify_ladder.json` |

Cài Python 3.14t: `python -m pip install uv` → `python -m uv python install 3.14t`.

## Giải thích

1. **Gloo all-reduce vs Ring formula (`allreduce_gloo.py`):**
   - Với `N=2` (`B_fitted_on_N2 = 202.2 MB/s`), công thức ring $T = 2\frac{N-1}{N}\frac{S}{B}$ khớp sát ở `S=4 MB` (`0.97x`) và `S=16 MB` (`1.00x`), hơi chậm hơn ở `S=64 MB` (`1.27x`) do áp lực bộ nhớ/cache.
   - Khi tăng `N=3, 4`, thời gian đo thực tế **nhanh hơn hẳn dự đoán ring** (`measured_over_pred = 0.23–0.42`): vì chạy nhiều process trên **cùng 1 máy** (loopback/shared-memory), Gloo dùng thuật toán tree/bcube tận dụng băng thông nội bộ nhiều lõi thay vì truyền tuần tự theo vòng với băng thông cố định của `N=2` (vốn bị nhiễu ở lượt đo đầu).

2. **Python 3.14t free-threading (`w1_freethreaded.py`):**
   - Trên Python 3.12 (`gil_enabled: true`), `W1 threads` không tăng tốc (`0.985x` ở `8` threads) vì GIL tuần tự hóa bytecode Python thuần.
   - Trên Python 3.14t (`gil_enabled: false`), các thread chạy song song thật trên nhiều lõi CPU nên `W1 threads` tăng tốc lên **`3.07x`** ở `8` threads (`0.772 s` so với `2.366 s` sequential), thậm chí nhanh hơn `processes` (`2.24x`) vì không tốn chi phí `spawn`/pickle trên Windows.

3. **Verification ladder GPU local (`verify_ladder.py`):**
   - **Bậc 1 (`driver`):** Kiểm tra `nvidia-smi` thấy GPU (`RTX 3050 Ti`), Driver `610.62`, hỗ trợ CUDA tối đa `13.3`.
   - **Bậc 2 (`torch build`):** Kiểm tra wheel `torch 2.11.0+cu128` build cho CUDA `12.8` (≤ `13.3`), cuDNN `91900`, và `arch_list` có `sm_86`.
   - **Bậc 3 (`CUDA init`):** Kiểm tra PyTorch khởi tạo CUDA runtime, nhận đúng GPU capability `(8, 6)` và `sm_in_build: true`.
   - **Bậc 4 (`kernel runs + correct`):** Chạy `matmul 2048×2048` (`11.618 ms`, `1.48 TFLOPS FP32`) và đối chiếu sai số với FP64 (`max_rel_err = 1.04e-6`).
   - **Bậc 5 (`cuDNN conv correct`):** Chạy phép tích chập qua cuDNN và kiểm tra sai số so với CPU (`conv_max_abs_err = 7.63e-6`).
