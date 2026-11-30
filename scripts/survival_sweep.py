"""Seeds 7001 to 7200 against docs/V2-CRITERIA.md, task 21."""

import numpy as np
import pandas as pd

from correlate.survival import survival_curve

hit = 0
for seed in range(7001, 7201):
    rng = np.random.default_rng(seed)
    t, c = rng.exponential(20, 300), rng.uniform(5, 30, 300)
    k = survival_curve(pd.Series(np.minimum(t, c)), pd.Series((t <= c).astype(int)))
    r = k[k["time"] <= 10].iloc[-1]
    hit += r["low"] <= np.exp(-0.5) <= r["high"]
print(f"covered {hit} of 200", "PASS" if 182 <= hit <= 198 else "FAIL")
