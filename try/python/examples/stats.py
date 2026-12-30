"""Uses the module of stats.nox."""
import time

import numpy as np
import stats

help(stats.rolling_mean)

xs = np.random.default_rng(1).normal(size=1_000_000).cumsum()
start = time.perf_counter()
smooth = stats.rolling_mean(xs, width=30)
print(f"{len(smooth):,} rolling means in {(time.perf_counter() - start) * 1000:.1f} ms")

stats.clip(xs, high=100)
print("largest after clip:", xs.max())

m = np.arange(6.0).reshape(2, 3)
print("rows", stats.totals(m), "columns", stats.totals(m, of="columns"))

try:
    stats.rolling_mean([1, 2, 3])
except TypeError as e:
    print("TypeError:", e)
