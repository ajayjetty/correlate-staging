"""'Why did it move?' against docs/V2-CRITERIA.md."""

import sys

import numpy as np
import pandas as pd

from correlate.drivers import split, why_moved

PRICE = {"a": 10.0, "b": 20.0, "c": 30.0, "d": 15.0, "lost": 12.0, "new": 25.0}


def period(rng, n, share, rise, segs):
    s = rng.choice(segs, n, p=share)
    u = rng.integers(1, 5, n)
    p = np.array([PRICE[x] * (1.05 if x == "b" and rise else 1.0) for x in s])
    return pd.DataFrame({"segment": s, "units": u, "amount": u * p * rng.uniform(0.9, 1.1, n)})


def expected(n0, n1, s0, s1, segs0, segs1):
    """Planted parts from the process itself (mean units 2.5, mean noise 1)."""

    def tab(n, share, segs, rise):
        q = pd.Series(np.array(share) * n * 2.5, index=segs)
        p = pd.Series([PRICE[x] * (1.05 if x == "b" and rise else 1.0) for x in segs], index=segs)
        return pd.DataFrame({"units": q, "amount": q * p})

    return split(tab(n0, s0, segs0, False), tab(n1, s1, segs1, True))


SEG0, SEG1 = ["a", "b", "c", "d", "lost"], ["a", "b", "c", "d", "new"]
S0, S1 = [0.3, 0.3, 0.2, 0.15, 0.05], [0.2, 0.4, 0.2, 0.15, 0.05]
truth = expected(2000, 2200, S0, S1, SEG0, SEG1)
inside, nonzero = dict.fromkeys(truth, 0), dict.fromkeys(truth, 0)
for seed in range(18001, 18041) if len(sys.argv) == 1 else []:
    rng = np.random.default_rng(seed)
    r = why_moved(pd.concat([period(rng, 2000, S0, False, SEG0).assign(period=0), period(rng, 2200, S1, True, SEG1).assign(period=1)]), 0, 1, draws=1000)
    for k in truth:
        inside[k] += r[k]["low"] <= truth[k] <= r[k]["high"]
        nonzero[k] += not r[k]["could_be_chance"]
print("planted", {k: round(v, 1) for k, v in truth.items()})
print("interval contains planted", inside, "excludes 0", nonzero)
ok1 = len(sys.argv) > 1 or all(inside[k] >= 34 and nonzero[k] >= 34 for k in ("volume", "mix", "price", "new and lost"))

FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 18501
VARY = FIRST >= 18701  # the corrected checks: sales counts drawn as Poisson, width relative to the total
zero_total = zero_price = 0
widths = {1: [], 2: []}
SAME = [0.3, 0.3, 0.2, 0.15, 0.05]


def count(rng, n):
    return int(rng.poisson(n)) if VARY else n


for seed in range(FIRST, FIRST + 100):
    rng = np.random.default_rng(seed)
    r = why_moved(
        pd.concat([period(rng, count(rng, 2000), SAME, False, SEG0).assign(period=0), period(rng, count(rng, 2000), SAME, False, SEG0).assign(period=1)]),
        0,
        1,
        draws=1000,
    )
    zero_total += r["change"]["could_be_chance"]
    zero_price += r["price"]["could_be_chance"]
    if seed < FIRST + 20:
        for k, n in ((1, 2000), (2, 1000)):
            a0 = period(rng, count(rng, n), SAME, False, SEG0)
            q = why_moved(pd.concat([a0.assign(period=0), period(rng, count(rng, n), SAME, False, SEG0).assign(period=1)]), 0, 1, draws=1000)
            widths[k].append((q["change"]["high"] - q["change"]["low"]) / (a0["amount"].sum() if VARY else 1.0))
ratio = np.mean(widths[2]) / np.mean(widths[1])
print(f"no change: total contains 0 in {zero_total}, price in {zero_price} of 100; width ratio at half the sales {ratio:.3f}")
ok2 = 90 <= zero_total <= 99 and 90 <= zero_price <= 99 and 1.25 <= ratio <= 1.6
print("PASS" if ok1 and ok2 else "FAIL")
