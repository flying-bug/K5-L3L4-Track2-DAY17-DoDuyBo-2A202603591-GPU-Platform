"""Bonus · verification ladder for the local GPU stack (driver -> CUDA runtime -> PyTorch -> real kernel).

Run from repo root:  python -m submission.bonus.verify_ladder
Each rung only runs if the one below passed; writes results/bonus/verify_ladder.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import time

OUT = "results/bonus/verify_ladder.json"


def rung_driver():
    q = "name,driver_version,compute_cap,memory.total"
    line = subprocess.run(["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader"],
                          capture_output=True, text=True, check=True).stdout.strip()
    head = subprocess.run(["nvidia-smi"], capture_output=True, text=True, check=True).stdout
    cuda_max = head.split("CUDA UMD Version:")[-1].split("|")[0].strip() if "CUDA UMD Version:" in head \
        else head.split("CUDA Version:")[-1].split("|")[0].strip()
    return {"nvidia_smi": line, "driver_supports_cuda_up_to": cuda_max}


def rung_torch_build():
    import torch
    return {"torch": torch.__version__, "built_for_cuda": torch.version.cuda,
            "cudnn": torch.backends.cudnn.version(), "arch_list": torch.cuda.get_arch_list()}


def rung_cuda_init():
    import torch
    assert torch.cuda.is_available(), "torch.cuda.is_available() is False"
    return {"device": torch.cuda.get_device_name(0), "capability": list(torch.cuda.get_device_capability(0)),
            "sm_in_build": f"sm_{''.join(map(str, torch.cuda.get_device_capability(0)))}" in torch.cuda.get_arch_list()}


def rung_kernel():
    import torch
    a = torch.randn(2048, 2048, device="cuda")
    ref = (a.double() @ a.double()).float()
    torch.cuda.synchronize(); t0 = time.perf_counter()
    for _ in range(10):
        c = a @ a
    torch.cuda.synchronize(); dt = (time.perf_counter() - t0) / 10
    err = (c - ref).abs().max().item() / ref.abs().max().item()
    assert err < 1e-3, f"GPU matmul disagrees with fp64 reference: rel err {err}"
    return {"matmul_2048_ms": round(dt * 1000, 3), "tflops_fp32": round(2 * 2048**3 / dt / 1e12, 2),
            "max_rel_err_vs_fp64": err}


def rung_cudnn_conv():
    import torch
    x = torch.randn(32, 3, 64, 64, device="cuda")
    w = torch.randn(64, 3, 3, 3, device="cuda")
    y = torch.nn.functional.conv2d(x, w, padding=1)
    y_cpu = torch.nn.functional.conv2d(x.cpu(), w.cpu(), padding=1)
    err = (y.cpu() - y_cpu).abs().max().item()
    assert err < 1e-2, f"cuDNN conv disagrees with CPU: {err}"
    return {"conv_max_abs_err_vs_cpu": err}


RUNGS = [("1 driver (nvidia-smi)", rung_driver), ("2 torch build (wheel CUDA)", rung_torch_build),
         ("3 CUDA init (torch sees GPU)", rung_cuda_init), ("4 kernel runs + correct", rung_kernel),
         ("5 cuDNN conv correct", rung_cudnn_conv)]

if __name__ == "__main__":
    out = {"time": time.time(), "rungs": []}
    for name, fn in RUNGS:
        try:
            r = {"rung": name, "ok": True, **fn()}
        except Exception as e:  # stop climbing: the failing rung names the broken layer
            r = {"rung": name, "ok": False, "error": f"{type(e).__name__}: {e}"}
        out["rungs"].append(r)
        print(("✓ " if r["ok"] else "✗ ") + json.dumps(r, ensure_ascii=False))
        if not r["ok"]:
            break
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(out, open(OUT, "w", encoding="utf-8"), indent=2, ensure_ascii=False)
