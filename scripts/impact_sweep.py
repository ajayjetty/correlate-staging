"""Row 8 against docs/V2-CRITERIA.md."""

import numpy as np
import pandas as pd

from correlate.impact import ab, promotion


def inside(r, v):
    return r["low"] <= v <= r["high"]


lift = sum(inside(ab(pd.Series((rng := np.random.default_rng(s)).random(5000) < 0.10), pd.Series(rng.random(5000) < 0.12)), 0.02) for s in range(20001, 20101))
none = sum(inside(ab(pd.Series((rng := np.random.default_rng(s)).random(5000) < 0.10), pd.Series(rng.random(5000) < 0.10)), 0.0) for s in range(20101, 20201))


def stores(seed, effect, drift=0.0):
    rng = np.random.default_rng(seed)
    level, week = rng.normal(0, 0.3, 60), rng.normal(0, 0.05, 20)
    rows = []
    for u in range(60):
        t = int(u < 20)
        for p in range(20):
            log_y = 6 + level[u] + week[p] + drift * t * p + np.log1p(effect) * t * (p >= 12) + rng.normal(0, 0.1)
            rows.append((u, p, t, np.exp(log_y)))
    return pd.DataFrame(rows, columns=["unit", "period", "treated", "y"])


promo = sum(inside(promotion(stores(s, 0.08), 12), 0.08) for s in range(20201, 20301))
flat = sum(inside(promotion(stores(s, 0.0), 12), 0.0) for s in range(20301, 20401))
warned = sum(not promotion(stores(s, 0.0, drift=0.01), 12)["pre_check"]["passed"] for s in range(20401, 20501))
print(f"test with lift: {lift}; no lift: {none}; promotion +8%: {promo}; promotion none: {flat}; drifting stores warned: {warned} (each of 100)")
ok = all(90 <= v <= 99 for v in (lift, none, promo, flat)) and warned >= 80
print("PASS" if ok else "FAIL")
