# Section 1 · GPU Optimisation Log (theo từng Tag)

## Baseline Profile (Nút thắt ban đầu)
- **Profile baseline:** Chờ dữ liệu `7.2 ms`, chuyển + tính `24.2 ms` mỗi step; tổng thời gian CPU `1.47 s` so với thời gian GPU `0.38 s` → GPU bị đói dữ liệu và nghẽn ở bước phát lệnh trên CPU.

## Các thay đổi theo Tag

1. **`gpu-preproc` (Chuyển tiền xử lý lên GPU)**
   - **Nút thắt:** Tiền xử lý ảnh trên CPU làm nghẽn pipeline nạp dữ liệu (`7.2 ms` chờ dữ liệu mỗi step).
   - **Đổi gì:** Đưa bước resize/normalize lên GPU.
   - **Số trước / sau:** Train tăng từ `692` lên `816` img/s; Infer tăng từ `1,721` lên `2,028` img/s.
   - **Vì sao:** Giảm thời gian chờ dữ liệu trên CPU và tận dụng tính song song của GPU.

2. **`infer-b256` (Tăng batch size inference lên 256)**
   - **Nút thắt:** Batch nhỏ không bão hòa được các SM trên RTX 3050 Ti và chịu chi phí kernel launch lớn.
   - **Đổi gì:** Tăng inference batch size lên `256`.
   - **Số trước / sau:** Infer tăng từ `2,028` lên `9,450` img/s; `p95` tăng từ `11.4` lên `23.98 ms`.
   - **Vì sao:** Batch lớn hơn khấu hao chi phí launch kernel và tăng độ bão hòa GPU, đổi lại latency mỗi batch tăng lên.

3. **`amp` (Automatic Mixed Precision — `fp16`)**
   - **Nút thắt:** Tính toán FP32 chưa tận dụng Tensor Core trên kiến trúc Ampere (`sm_86`).
   - **Đổi gì:** Bật `torch.amp` dùng `fp16`.
   - **Số trước / sau:** Infer tăng từ `9,450` lên `13,540` img/s; nhưng Train đứng yên ở `692` img/s.
   - **Vì sao:** Ở inference (`batch=256`), Tensor Core `fp16` giúp tăng tốc mạnh. Ở training (`batch=16`), CPU bị chặn ở bước phát lệnh (launch-bound) nên GPU không nhanh hơn được.

4. **`train-b128` (Batch size training = 128)**
   - **Nút thắt:** Training với `batch=16` bị CPU launch-bound (`692` img/s).
   - **Đổi gì:** Tăng training batch size lên `128` (`bench_train-b128.json`).
   - **Số trước / sau:** Train tăng từ `692` lên `3,163` img/s (loss `1.848` so với `1.854` của baseline); lượt đo cuối của `train-b128` đạt `X_gpu_img_s = 12,517.96` img/s (`p50 = 15.79 ms`, `p95 = 16.69 ms`, `T_cold_s = 0.25 s`).
   - **Vì sao:** Giảm số lần phát lệnh từ CPU trên mỗi epoch, giữ GPU bận liên tục.

5. **`workers4` (Thay đổi KHÔNG giúp ích — giữ lại làm đối chứng)**
   - **Nút thắt:** Thử tăng `DataLoader num_workers=4` trên Windows để nạp dữ liệu song song.
   - **Số trước / sau:** Train giảm từ `816` xuống `507` img/s; cold start tăng từ `0.2 s` lên `5.9 s`.
   - **Vì sao:** Trên Windows, `multiprocessing` dùng `spawn` (tạo mới interpreter và import lại PyTorch cho từng worker) nên chi phí spawn và IPC lớn hơn lợi ích đọc dữ liệu.
