"""Seeds 2001 to 2040 against docs/V2-CRITERIA.md, task 22."""

import numpy as np
import pandas as pd

from correlate.survival import hazard


def make(seed: int, n: int = 600, months: int = 24) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    out = []
    for e in range(n):
        for m in range(months):
            x, z = rng.normal(), rng.normal()
            wait = rng.exponential(1 / (0.03 * np.exp(0.6 * x)))
            out.append((e, float(m), m + min(wait, 1.0), int(wait < 1), x, z))
            if wait < 1:
                break
    return pd.DataFrame(out, columns=["entity", "start", "stop", "event", "x", "z"])


if __name__ == "__main__":
    res = [hazard(make(s), ["x", "z"]) for s in range(2001, 2041)]
    mean = np.mean([r["x"]["log_hazard"] for r in res])
    cover = sum(r["x"]["low"] <= 0.6 <= r["x"]["high"] for r in res)
    false = sum(r["z"]["low"] > 0 or r["z"]["high"] < 0 for r in res)
    print(f"mean {mean:.4f}; covered {cover} of 40; placebo excluded zero {false} of 40")
    print("PASS" if abs(mean - 0.6) < 0.05 and cover >= 35 and false <= 5 else "FAIL")
