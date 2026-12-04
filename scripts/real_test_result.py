"""Row 8 on a real randomised test (RAND Health Insurance Experiment, public domain, ships with statsmodels)."""

import numpy as np
from statsmodels.datasets import randhie

from correlate.impact import ab

d = randhie.load_pandas().data
traits = d.drop(columns="mdvis")
person = (traits != traits.shift()).any(axis=1).cumsum()
p = d.assign(person=person).groupby("person").agg(visits=("mdvis", "mean"), price=("lncoins", "first"), deductible=("idp", "first"))
is_free = (p["price"] == 0) & (p["deductible"] == 0)
free, pays = p.loc[is_free, "visits"], p.loc[~is_free, "visits"]
r = ab(free, pays)
print(
    f"free {r['a_mean']:.2f} visits ({r['a_n']} people), paying {r['b_mean']:.2f} ({r['b_n']}): {r['difference']:+.2f}, range {r['low']:+.2f} to {r['high']:+.2f}"
)
rng, inside = np.random.default_rng(32001), 0
for _ in range(1000):
    half = rng.permutation(len(free)) < len(free) // 2
    q = ab(free[half], free[~half])
    inside += q["low"] <= 0 <= q["high"]
print(f"random halves of the free group: range contains 0 in {inside} of 1,000")
print("PASS" if r["high"] < 0 and 930 <= inside <= 970 else "FAIL")
