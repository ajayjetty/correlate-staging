"""Row 10 against docs/V2-CRITERIA.md. Data made by the BG/NBD and gamma-gamma process itself."""

import numpy as np
import pandas as pd

from correlate.value import expected_purchases, expected_spend, value

TRUE = {"r": 0.25, "alpha": 4.0, "a": 0.8, "b": 2.5}
SPEND = {"p": 6.0, "q": 4.0, "gamma": 15.0}
START = pd.Timestamp("2024-01-01")
END = START + pd.Timedelta(weeks=52)
HORIZON = END + pd.Timedelta(weeks=26)


def make(seed, n=3000):
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        lam = rng.gamma(TRUE["r"], 1 / TRUE["alpha"])
        drop = rng.beta(TRUE["a"], TRUE["b"])
        nu = rng.gamma(SPEND["q"], 1 / SPEND["gamma"])
        t = rng.uniform(0, 26)
        rows.append((i, t, rng.gamma(SPEND["p"], 1 / nu)))
        while True:
            t += rng.exponential(1 / lam) if lam > 0 else np.inf
            if t >= 78:
                break
            rows.append((i, t, rng.gamma(SPEND["p"], 1 / nu)))
            if rng.random() < drop:
                break
    d = pd.DataFrame(rows, columns=["id", "w", "amount"])
    d["time"] = START + pd.to_timedelta(d["w"] * 7, unit="D")
    return d


def main():
    cover = dict.fromkeys(TRUE, 0)
    total_ok = top_ok = 0
    for seed in range(21001, 21101):
        d = make(seed)
        c, fit = value(d, END)
        for k in TRUE:
            cover[k] += fit["buying"][k]["low"] <= TRUE[k] <= fit["buying"][k]["high"]
        later = d[(d["time"] >= END) & (d["time"] < HORIZON)]
        actual_n = later.groupby("id").size().reindex(c.index).fillna(0)
        actual_v = later.groupby("id")["amount"].sum().reindex(c.index).fillna(0)
        total_ok += abs(c["purchases_next"].sum() / actual_n.sum() - 1) <= 0.05
        truth = {k: {"value": v} for k, v in TRUE.items()}
        oracle = expected_purchases(c, truth, 26) * expected_spend(c, SPEND)
        k = len(c) // 10
        share = actual_v[c["value_next"].nlargest(k).index].sum() / actual_v.sum()
        best = actual_v[pd.Series(oracle, index=c.index).nlargest(k).index].sum() / actual_v.sum()
        top_ok += share >= 0.9 * best
    print("intervals contain true", cover, f"; totals within 5%: {total_ok}; top 10% at least 90% of best: {top_ok} (each of 100)")
    print("PASS" if all(88 <= v <= 99 for v in cover.values()) and total_ok >= 90 and top_ok >= 90 else "FAIL")


if __name__ == "__main__":
    main()
