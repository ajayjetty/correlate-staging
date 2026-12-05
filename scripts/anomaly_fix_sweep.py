"""Row 7 fix (2026-12-05): the closures and rising-season checks in docs/V2-CRITERIA.md.

The existing bars run with `scripts/anomaly_sweep.py <first seed>`.
Usage: python scripts/anomaly_fix_sweep.py [closures first seed, default 19701] [season first seed, default 19801]
"""

import sys

import numpy as np
import pandas as pd

from correlate.anomaly import flag

DAYS = 400
CLOSE = int(sys.argv[1]) if len(sys.argv) > 1 else 19701
SEASON = int(sys.argv[2]) if len(sys.argv) > 2 else 19801
idx = pd.date_range("2024-01-01", periods=DAYS)
week = np.asarray(1 + 0.25 * np.sin(2 * np.pi * idx.dayofweek / 7))


def base(rng, level=1.0):
    return 1000 * level * week * rng.normal(1, 0.05, DAYS)


# Closures: two empty open days, then a spike or drop of 8 noise widths 14 to 28 days later.
hit = n = empty_flagged = 0
for seed in range(CLOSE, CLOSE + 20):
    rng = np.random.default_rng(seed)
    for _ in range(20):
        v = base(rng)
        c = int(rng.integers(100, 300))
        v[c : c + 2] = 0
        p = c + int(rng.integers(14, 29))
        v[p] += rng.choice([-1, 1]) * 8 * 0.05 * 1000 * week[p]
        f = flag(pd.Series(v, index=idx))["flagged"]
        hit += bool(f.loc[idx[p]])
        empty_flagged += int(f.loc[idx[c] : idx[c + 1]].sum())
        n += 1
print(f"closures: spike after a closure caught {hit} of {n} ({hit / n:.1%}); empty days flagged {empty_flagged} of {2 * n}")
closures_ok = hit / n >= 0.9

# Rising season: flat, then up 30% in a straight line over 12 weeks, then flat at the new level.
judged = false = up_hit = up_n = down_hit = down_n = 0
for seed in range(SEASON, SEASON + 20):
    rng = np.random.default_rng(seed)
    for _ in range(20):
        t0 = int(rng.integers(70, 220))
        level = np.interp(np.arange(DAYS), [t0, t0 + 84], [1.0, 1.3])
        f = flag(pd.Series(base(rng, level), index=idx))
        judged += len(f)
        false += int(f["flagged"].sum())
        v = base(rng, level)
        days = rng.choice(np.arange(t0, t0 + 84), 10, replace=False)
        sign = rng.choice([-1, 1], 10)
        v[days] += sign * 8 * 0.05 * 1000 * level[days] * week[days]
        got = flag(pd.Series(v, index=idx))["flagged"].loc[idx[days]].to_numpy()
        up_hit, up_n = up_hit + int(got[sign > 0].sum()), up_n + int((sign > 0).sum())
        down_hit, down_n = down_hit + int(got[sign < 0].sum()), down_n + int((sign < 0).sum())
fr = 1000 * false / judged
print(f"rising season: {false} false flags in {judged} judged days ({fr:.2f} per 1,000)")
print(f"   spikes of 8 during the rise: up {up_hit} of {up_n} ({up_hit / up_n:.1%}), down {down_hit} of {down_n} ({down_hit / down_n:.1%})")
season_ok = fr <= 2 and up_hit / up_n >= 0.9 and down_hit / down_n >= 0.9
print("closures", "PASS" if closures_ok else "FAIL", "| rising season", "PASS" if season_ok else "FAIL")
