"""Task 30 on the worked example, docs/V2-CRITERIA.md."""

import tempfile

import numpy as np
import pandas as pd

from correlate import causal, example
from correlate.config import load_study
from correlate.effects import doubly_robust
from correlate.history import read_tables
from correlate.panel import build_panel


def hidden(seed: int, n: int = 3000) -> np.ndarray:
    rng = np.random.default_rng(seed)
    rng.integers(0, 18, size=n)
    rng.integers(0, example.STEP, size=n)
    rng.random(n)
    rng.integers(1, 40, size=n)
    rng.choice(["north", "south", "east", "west"], size=n)
    return rng.normal(size=n)


def sig(v):
    return 1 / (1 + np.exp(-v))


err, cov, reg, ipw = [], 0, [], []
for seed in range(15001, 15031):
    with tempfile.TemporaryDirectory() as tmp:
        study = load_study(example.make(tmp, seed=seed))
        d = build_panel(study, read_tables(study), []).rows
    d["t"] = (d["discount_offer_count"] > 0).astype(float)
    z = -3.6 + 0.35 * d["support_ticket_count"] + 0.8 * d["late_invoices"] - 0.6 * hidden(seed)[d["entity"].str[1:].astype(int)]
    z += 0.5 * d["plan=basic"] if "plan=basic" in d else 0.5 * (1 - d["plan=pro"])
    truth = float((sig(z - 0.7) - sig(z)).mean())
    conf = list(study.causes[0].confounders)
    r = doubly_robust(d, "t", conf, conf)
    err.append(r["risk_difference"] - truth)
    cov += r["low"] <= truth <= r["high"]
    _, _, coef = causal._fit(d, "t", conf)
    reg.append(causal._risk_difference(d, "t", conf, coef) - truth)
    ipw.append(causal._ipw(d, "t", conf)[0] - truth)
f = pd.DataFrame({"dr": err, "regression": reg, "weighting": ipw})
print(f.agg(["mean", "std"]).round(5).to_string())
print(f"covered {cov} of 30", "PASS" if abs(np.mean(err)) < 0.005 and cov >= 25 else "FAIL")
