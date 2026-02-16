import time
import numpy as np

def benchmark_wall(label, func, n_repeat=3):
    """
    Measure wall time of `func()` over `n_repeat` runs.
    Returns dict with mean/std/min times.
    """
    times = []
    for _ in range(n_repeat):
        t0 = time.perf_counter()
        func()
        times.append(time.perf_counter() - t0)

    times = np.asarray(times)
    return {
        "label": label,
        "mean": times.mean(),
        "std": times.std(ddof=1) if n_repeat > 1 else 0.0,
        "min": times.min(),
    }

def report_wall(a, b):
    speedup = a["mean"] / b["mean"]
    return f"{a['label']} → {b['label']}: speedup = {speedup:.2f}x"

