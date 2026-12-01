# Section 2 · Concurrency, Scaling & Autoscaling Findings

## 1. Matrix Results (`n_workers = 8`)

| Workload | Sequential (s) | Threads (s) | Processes (s) | Async (s) | Best Mode & Why |
| --- | --- | --- | --- | --- | --- |
| `w1` (route_cost, pure Python) | `2.628` | `2.700` (0.97x) | `0.914` (2.88x) | `2.590` (1.01x) | **Processes** — pure Python CPU work is serialized by the GIL in threads/async. |
| `w2` (checksum, `sha256` in C) | `1.994` | `0.396` (5.03x) | `0.776` (2.57x) | `2.077` (0.96x) | **Threads** — `hashlib` releases the GIL in C, avoiding process spawn/IPC overhead. |
| `w3` (remote_call, I/O-bound) | `6.836` | `0.856` (7.99x) | `1.245` (5.49x) | `0.926` (7.38x) | **Threads / Async** — both overlap I/O wait cleanly (~7.4x–8.0x) with minimal overhead. |

## 2. Scaling & Amdahl's Law (`w1/processes`)

| Workers (`n`) | Time (s) | Speed-up |
| --- | --- | --- |
| `1` | `2.545` | `1.00x` |
| `2` | `1.433` | `1.78x` |
| `4` | `0.996` | `2.56x` |
| `8` | `0.929` | `2.74x` |

- **Serial fraction `s`:** Using Amdahl's law $S(n) = \frac{1}{s + (1-s)/n}$ at $n=8$ ($S(8) \approx 2.74$), $s \approx 0.274$ (~27.4% serial overhead from process spawn, pickling, and result aggregation on Windows).

## 3. Autoscaling Policy Comparison

| Policy | p95 Wait (s) | Total Cost (worker-seconds) | Trade-off |
| --- | --- | --- | --- |
| **CPU Policy** | `169` s | `253` worker-s | Reactive to CPU utilization; lags behind sudden bursts, causing severe queue buildup (`169` s p95 wait). |
| **Queue Policy** (drain 2 s, hold 10 s) | `1` s | `445` worker-s | Scales proactively on queue depth; cuts p95 wait by **169x** (`1` s) at ~1.76x higher worker-seconds. |
