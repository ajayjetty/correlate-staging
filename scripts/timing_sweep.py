"""Tasks 23 and 24 against docs/V2-CRITERIA.md."""

import numpy as np
import pandas as pd

from correlate.history import View
from correlate.timing import link, trends

n, K = 2000, 40
ats = [pd.Timestamp(2024, m, 28) for m in range(1, 13)]


def sig(v):
    return 1 / (1 + np.exp(-v))


def trend_rows(seed, effect):
    rng = np.random.default_rng(seed)
    out = []
    ids = np.arange(n)
    ents = pd.DataFrame({"start": pd.Timestamp(2020, 1, 1)}, index=ids)
    for at in ats:
        parts = [pd.DataFrame({"id": np.repeat(ids, rng.poisson(3, n)), "time": at - pd.Timedelta(days=d), "kind": "use"}) for d in (5, 25)]
        f = trends(View(at, ents, pd.concat(parts), None), pd.Timedelta(days=30), ["use"])["use_trend"]
        out.append(pd.DataFrame({"entity": ids, "at": at, "x": f.to_numpy(), "label": (rng.random(n) < sig(-3 + effect * f.to_numpy())).astype(int)}))
    return pd.concat(out)


def excl(r):
    return r["low"] > 0 or r["high"] < 0


r = [link(trend_rows(13001 + s, 1.0), "x") for s in range(K)]
m, c = np.mean([x["log_odds"] for x in r]), sum(x["low"] <= 1 <= x["high"] for x in r)
f = sum(excl(link(trend_rows(13501 + s, 0.0), "x")) for s in range(K))
print(f"23 mean {m:.3f} covered {c} of {K}; no effect excluded zero {f}", "PASS" if abs(m - 1) < 0.05 and c >= 34 and f <= 5 else "FAIL")


def season_rows(seed):
    rng = np.random.default_rng(seed)
    out = []
    for at in ats:
        w = np.sin(2 * np.pi * at.month / 12)
        x = rng.poisson(np.exp(1 + 0.5 * w), n)
        out.append(pd.DataFrame({"entity": np.arange(n), "at": at, "x": x, "label": (rng.random(n) < sig(-2.5 + 0.8 * w)).astype(int)}))
    return pd.concat(out)


d = [season_rows(14001 + s) for s in range(K)]
a, b = sum(excl(link(x, "x")) for x in d), sum(excl(link(x, "x", month=True)) for x in d)
print(f"24 excluded zero: without {a}, with month {b} of {K}", "PASS" if a >= 34 and b <= 5 else "FAIL")
