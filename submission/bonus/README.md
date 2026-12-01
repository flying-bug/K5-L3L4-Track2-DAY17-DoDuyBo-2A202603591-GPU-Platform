# Bonus · cách chạy và file kết quả

Chạy tại root repo. Mỗi script ghi JSON vào `results/bonus/`.

| Bonus | Lệnh | Kết quả |
|---|---|---|
| gloo all-reduce vs ring (+2) | `python -m submission.bonus.allreduce_gloo` (đổi thứ tự N: `NS=4,3,2`) | `allreduce_gloo_run1_order234.json`, `allreduce_gloo_run2_order432.json` |
| Python 3.14t (+1) | `python -m submission.bonus.w1_freethreaded` rồi chạy lại bằng `python3.14t` | `w1_py312.json`, `w1_py314t.json`, `w1_py314t_run1.json` (lượt đầu, bị nhiễu) |
| Verification ladder GPU local (+1) | `python -m submission.bonus.verify_ladder` | `verify_ladder.json` |

Cài Python 3.14t: `python -m pip install uv` → `python -m uv python install 3.14t`.

## Giải thích

<!-- TODO (tự viết): ring formula khớp/không khớp ở đâu và vì sao; vì sao W1 threads tăng tốc trên 3.14t; mỗi bậc ladder kiểm tầng nào -->
