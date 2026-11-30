"""Tasks 27, 29, 30 against docs/V2-CRITERIA.md."""

import numpy as np
import pandas as pd

from correlate.effects import by_group, by_level, doubly_robust


def sig(v):
    return 1 / (1 + np.exp(-v))


N, K = 3000, 40
rng0 = np.random.default_rng(1)
Z = rng0.integers(0, 2, 1_000_000)
truth = float((sig(-1.5 + 1.0 * Z + 0.6) - sig(-1.5 + 1.0 * Z)).mean())
for name, oc, tc in (("outcome model wrong", [], ["z"]), ("treatment model wrong", ["z"], []), ("both wrong", [], [])):
    r = []
    for s in range(K):
        rng = np.random.default_rng(10001 + s)
        z = rng.integers(0, 2, N).astype(float)
        t = (rng.random(N) < sig(-1 + 1.5 * z)).astype(float)
        y = (rng.random(N) < sig(-1.5 + 1.0 * z + 0.6 * t)).astype(int)
        r.append(doubly_robust(pd.DataFrame({"entity": range(N), "label": y, "t": t, "z": z}), "t", oc, tc))
    m, c = np.mean([x["risk_difference"] for x in r]), sum(x["low"] <= truth <= x["high"] for x in r)
    ok = abs(m - truth) > 0.02 if name == "both wrong" else abs(m - truth) < 0.01 and c >= 34
    print(f"30 {name}: truth {truth:.4f} mean {m:.4f} covered {c} of {K}", "PASS" if ok else "FAIL")


def levels(effect, seed):
    rng = np.random.default_rng(seed)
    z = rng.integers(0, 2, N).astype(float)
    t = np.where(rng.random(N) < 0.3 + 0.2 * z, 1 + (rng.random(N) < 0.4 + 0.2 * z), 0).astype(float)
    y = (rng.random(N) < sig(-1.5 + 1.0 * z + effect * t)).astype(int)
    return by_level(pd.DataFrame({"entity": range(N), "label": y, "t": t, "z": z}), "t", ["z"])


r = [levels(0.4, 11001 + s) for s in range(K)]
for v in (1.0, 2.0):
    m, c = np.mean([x[v]["log_odds"] for x in r]), sum(x[v]["low"] <= 0.4 * v <= x[v]["high"] for x in r)
    print(f"29 level {v:g}: mean {m:.3f} covered {c} of {K}", "PASS" if abs(m - 0.4 * v) < 0.05 and c >= 34 else "FAIL")
f = sum(x[2.0]["low"] > 0 or x[2.0]["high"] < 0 for x in (levels(0.0, 11501 + s) for s in range(K)))
print(f"29 no effect: level 2 called non-zero {f} of {K}", "PASS" if f <= 5 else "FAIL")


def grp(one, seed):
    rng = np.random.default_rng(seed)
    g = rng.integers(0, 5, N)
    t = rng.integers(0, 2, N).astype(float)
    y = (rng.random(N) < sig(-1 + np.where(g == 0, one, 0.2) * t)).astype(int)
    return by_group(pd.DataFrame({"entity": range(N), "label": y, "t": t, "g": g.astype(str)}), "t", "g", [])


hit = sum(grp(0.8, 12001 + s)["0"]["differs"] for s in range(K))
none = sum(not any(x["differs"] for x in grp(0.2, 12501 + s).values()) for s in range(K))
print(f"27 different group found {hit} of {K}", "PASS" if hit >= 34 else "FAIL")
print(f"27 equal groups, none reported {none} of {K}", "PASS" if none >= 34 else "FAIL")
