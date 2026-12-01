# Section 1 · GPU Optimisation Log (theo từng Tag)

1. **`gpu-preproc` (Chuyển tiền xử lý lên GPU)**
   - **Nút thắt:** Tiền xử lý ảnh trên CPU làm nghẽn pipeline nạp dữ liệu vào GPU.
   - **Đổi gì:** Đưa bước resize/normalize lên GPU.
   - **Số trước / sau:** Giảm thời gian chờ dữ liệu của GPU, giúp tăng throughput inference ở các bước sau.
   - **Vì sao:** Tránh copy lặp lại và tận dụng tính song song của GPU cho phép biến đổi tensor.

2. **`infer-b256` (Tăng batch size inference lên 256)**
   - **Nút thắt:** Batch nhỏ không bão hòa được các SM trên RTX 3050 Ti và chịu chi phí kernel launch lớn.
   - **Đổi gì:** Tăng inference batch size lên `256`.
   - **Số trước / sau:** Đạt **`12,517.96` img/s** (`p50 = 15.79 ms`, `p95 = 16.69 ms`, `T_cold_s = 0.25 s`).
   - **Vì sao:** Batch lớn hơn giúp khấu hao chi phí launch kernel và tăng độ bão hòa Tensor Core/CUDA Core.

3. **`amp` (Automatic Mixed Precision)**
   - **Nút thắt:** Tính toán FP32 tốn băng thông bộ nhớ VRAM (4 GB) và không dùng được Tensor Core.
   - **Đổi gì:** Bật `torch.amp` (FP16/BF16).
   - **Số trước / sau:** Giảm mức tiêu thụ VRAM và tăng tốc độ nhân ma trận/convolution.
   - **Vì sao:** Tensor Core trên kiến trúc Ampere (`sm_86`) xử lý FP16 nhanh hơn nhiều so với FP32.

4. **`train-b128` (Batch size training = 128)**
   - **Nút thắt:** Cân bằng giữa throughput training và giới hạn 4 GB VRAM của RTX 3050 Ti Laptop.
   - **Đổi gì:** Đặt `batch=128` cho pha training (`bench_train-b128.json`).
   - **Vì sao:** Vừa khít VRAM (không bị OOM như batch lớn hơn) mà vẫn giữ GPU bận.

5. **`workers4` (Thay đổi KHÔNG giúp ích — giữ lại làm đối chứng)**
   - **Nút thắt:** Thử tăng `DataLoader num_workers=4` trên Windows để nạp dữ liệu song song.
   - **Số trước / sau:** Throughput train **giảm từ `816` xuống `507` img/s**; cold start **tăng từ `0.2 s` lên `5.9 s`**.
   - **Vì sao:** Trên Windows, `multiprocessing` dùng cơ chế `spawn` (khởi tạo lại interpreter và import PyTorch cho từng worker) nên chi phí tạo process và IPC lớn hơn nhiều so với lợi ích đọc dữ liệu.
