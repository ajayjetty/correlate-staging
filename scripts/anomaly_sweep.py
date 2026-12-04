"""Row 7 against docs/V2-CRITERIA.md."""

import sys

import numpy as np
import pandas as pd

from correlate.anomaly import flag

DAYS = 400
idx = pd.date_range("2024-01-01", periods=DAYS)
week = np.asarray(1 + 0.25 * np.sin(2 * np.pi * idx.dayofweek / 7))


def base(rng):
    return 1000 * week * rng.normal(1, 0.05, DAYS)


judged = false = big_hit = big_n = small_hit = small_n = shift_ok = shift_n = after = after_n = 0
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 19001
for seed in range(FIRST, FIRST + 20):
    rng = np.random.default_rng(seed)
    for _ in range(20):
        f = flag(pd.Series(base(rng), index=idx))
        judged += len(f)
        false += int(f["flagged"].sum())
        for size, kind in ((8, "big"), (3, "small")):
            v = base(rng)
            days = rng.choice(np.arange(70, DAYS), 10, replace=False)
            sign = rng.choice([-1, 1], 10)
            v[days] += sign * size * 0.05 * 1000 * week[days]
            got = flag(pd.Series(v, index=idx))["flagged"].loc[idx[days]].sum()
            if kind == "big":
                big_hit, big_n = big_hit + got, big_n + 10
            else:
                small_hit, small_n = small_hit + got, small_n + 10
        v = base(rng)
        at = int(rng.integers(100, 300))
        v[at:] *= 1.3
        f = flag(pd.Series(v, index=idx))["flagged"]
        shift_ok += bool(f.loc[idx[at] : idx[at + 2]].any())
        shift_n += 1
        after += int(f.loc[idx[at + 63] :].sum())
        after_n += len(f.loc[idx[at + 63] :])
fr = 1000 * false / judged
print(f"clean: {false} false flags in {judged} judged days ({fr:.2f} per 1,000)")
print(f"spikes of 8: {big_hit} of {big_n} ({big_hit / big_n:.1%}); spikes of 3: {small_hit} of {small_n} ({small_hit / small_n:.1%})")
print(f"level shift flagged within 3 days: {shift_ok} of {shift_n}; flags from 9 weeks after the shift: {after} in {after_n} days")
print("PASS" if fr <= 2 and big_hit / big_n >= 0.9 and shift_ok / shift_n >= 0.9 else "FAIL")
