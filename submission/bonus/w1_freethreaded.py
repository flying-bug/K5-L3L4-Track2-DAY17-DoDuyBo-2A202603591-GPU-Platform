"""Bonus · W1 (pure-Python, holds the GIL) with threads vs processes, on a normal and a free-threaded Python.

Run from repo root with each interpreter:
    python -m submission.bonus.w1_freethreaded            # 3.12, GIL on
    <python3.14t> -m submission.bonus.w1_freethreaded     # 3.14t, GIL off
Writes results/bonus/w1_<impl>.json. Uses the lab's own time_one(), so the work is identical to the matrix.
"""
from __future__ import annotations

import json
import os
import sys
import sysconfig
import time

from lab.s2.measure import time_one

NS = [1, 2, 4, 8]

if __name__ == "__main__":
    gil = sys._is_gil_enabled() if hasattr(sys, "_is_gil_enabled") else True
    tag = f"py{sys.version_info.major}{sys.version_info.minor}{'t' if sysconfig.get_config_var('Py_GIL_DISABLED') else ''}"
    seq = time_one("w1", "sequential", 1)
    out = {"time": time.time(), "python": sys.version, "gil_enabled": gil, "sequential_s": seq, "modes": {}}
    print(f"{tag}  GIL enabled: {gil}  sequential {seq:.2f}s")
    for mode in ("threads", "processes"):
        out["modes"][mode] = {}
        for n in NS:
            s = time_one("w1", mode, n)
            out["modes"][mode][n] = {"seconds": s, "speedup": seq / s}
            print(f"  {mode:9s} n={n}  {s:.2f}s  speed-up {seq / s:.2f}x")
    os.makedirs("results/bonus", exist_ok=True)
    json.dump(out, open(f"results/bonus/w1_{tag}.json", "w"), indent=2)
