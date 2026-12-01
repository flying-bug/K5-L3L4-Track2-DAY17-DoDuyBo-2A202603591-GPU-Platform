"""Bonus · gloo all-reduce on CPU vs the ring formula  T = 2(N-1)/N · S / B.

Run from repo root:  python -m submission.bonus.allreduce_gloo
Writes results/bonus/allreduce_gloo.json. B is fitted on N=2 only, then used to predict N=3,4.
"""
from __future__ import annotations

import json
import os
import statistics
import time

import torch
import torch.distributed as dist
import torch.multiprocessing as mp

SIZES_MB = [4, 16, 64]
NS = [int(n) for n in os.environ.get("NS", "2,3,4").split(",")]  # run order; must include 2 (fit)
REPS = 10
OUT = "results/bonus/allreduce_gloo.json"


def worker(rank, n, port, q):
    os.environ.update(MASTER_ADDR="127.0.0.1", MASTER_PORT=str(port), USE_LIBUV="0")
    dist.init_process_group("gloo", rank=rank, world_size=n)
    res = {}
    for mb in SIZES_MB:
        x = torch.ones(mb * 2**20 // 4, dtype=torch.float32)
        dist.all_reduce(x)  # warm-up: connection setup is not part of the formula
        ts = []
        for _ in range(REPS):
            dist.barrier()
            t0 = time.perf_counter()
            dist.all_reduce(x)
            ts.append(time.perf_counter() - t0)
        assert x[0].item() == n ** (REPS + 1), "all-reduce result is wrong"  # each call multiplies by n
        res[mb] = statistics.median(ts)
    if rank == 0:
        q.put(res)
    dist.destroy_process_group()


def measure(n, port):
    q = mp.get_context("spawn").SimpleQueue()
    mp.start_processes(worker, args=(n, port, q), nprocs=n, start_method="spawn")
    return q.get()


if __name__ == "__main__":
    meas = {n: measure(n, 29500 + n) for n in NS}
    # fit B on N=2: T = 2(N-1)/N · S / B  ->  B = factor · S / T, median over sizes
    f = lambda n: 2 * (n - 1) / n
    B = statistics.median(f(2) * mb / meas[2][mb] for mb in SIZES_MB)  # MB/s
    rows = []
    for n in NS:
        for mb in SIZES_MB:
            pred = f(n) * mb / B
            rows.append({"N": n, "S_MB": mb, "measured_s": round(meas[n][mb], 5),
                         "ring_pred_s": round(pred, 5), "measured_over_pred": round(meas[n][mb] / pred, 2)})
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out = {"time": time.time(), "torch": torch.__version__, "cpu_count": os.cpu_count(), "reps": REPS,
           "B_fitted_on_N2_MB_s": round(B, 1), "rows": rows}
    json.dump(out, open(OUT, "w"), indent=2)
    print(f"B (fit on N=2) = {B:.0f} MB/s")
    for r in rows:
        print(f"N={r['N']} S={r['S_MB']:>3} MB  measured {r['measured_s']*1000:8.2f} ms  "
              f"ring {r['ring_pred_s']*1000:8.2f} ms  ratio {r['measured_over_pred']}")
