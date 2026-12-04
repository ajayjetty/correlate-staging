"""docs/V2-CRITERIA.md, random intercept: does it contain the planted values? Made-up data only.

Usage: python scripts/mixed_sweep.py [example_seeds]
"""

import sys
import tempfile

import numpy as np
import pandas as pd

from correlate import causal, example
from correlate.config import load_study
from correlate.history import read_tables
from correlate.mixed import random_intercept
from correlate.panel import build_panel, usable_features
from correlate.stats import Z95, logit

TERMS = {"support_ticket_count": 0.35, "late_invoices": 0.80, "plan=basic": 0.50, "discount (cause)": -0.70}


def repeated(seed: int, n: int = 1000, m: int = 8) -> tuple[np.ndarray, pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(seed)
    entity = np.repeat(np.arange(n), m)
    x = rng.normal(size=n * m)
    chance = 1 / (1 + np.exp(1 - 0.5 * x - rng.normal(size=n)[entity]))
    return (rng.random(n * m) < chance).astype(float), pd.DataFrame({"x": x}), entity


right = []
for seed in range(24001, 24041):
    y, x, e = repeated(seed)
    f, spread = random_intercept(y, x, e)
    right.append((f.coef["x"], f.se["x"], logit(y, x, e).coef["x"], spread))
r = np.array(right)
print(
    f"right model: mean {r[:, 0].mean():.4f} (0.5), covered {(abs(r[:, 0] - 0.5) <= Z95 * r[:, 1]).sum()} of 40, spread {r[:, 3].mean():.3f} (1); plain mean {r[:, 2].mean():.4f}",
    flush=True,
)

N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
got: dict[str, list] = {"plain": [], "random intercept": []}
spreads = []
for seed in range(23001, 23001 + N):
    with tempfile.TemporaryDirectory() as tmp:
        study = load_study(example.make(tmp, seed=seed))
        panel = build_panel(study, read_tables(study), [])
    rows = panel.rows.copy()
    rows["t"] = (rows["discount_offer_count"] > 0).astype(float)
    train = rows[rows["part"] == "train"]
    cause_x = pd.concat([rows[["t"]], causal.flexible(rows, list(study.causes[0].confounders))], axis=1)
    jobs = [(train, train[[f.name for f in usable_features(panel)]], list(TERMS)[:3]), (rows, cause_x, ["t"])]
    plain, mixed = [], []
    for d, x, names in jobs:
        y, e = d["label"].to_numpy(), d["entity"].to_numpy()
        f = logit(y, x, e)
        m, spread = random_intercept(y, x, e)
        plain += [(f.coef[k], f.se[k]) for k in names]
        mixed += [(m.coef[k], m.se[k]) for k in names]
        spreads.append(spread)
    got["plain"].append(plain)
    got["random intercept"].append(mixed)

true = np.array(list(TERMS.values()))
width = np.array(got["plain"])[:, :, 1].mean(axis=0)
for name, values in got.items():
    a = np.array(values)
    est, se = a[:, :, 0], a[:, :, 1]
    print(f"{name}: covered {(abs(est - true) <= Z95 * se).sum()} of {4 * N}")
    for j, k in enumerate(TERMS):
        print(
            f"  {k}: bias {est[:, j].mean() - true[j]:+.4f} (se {est[:, j].std(ddof=1) / N**0.5:.4f}); covered {(abs(est[:, j] - true[j]) <= Z95 * se[:, j]).sum()};"
            f" excludes 0 in {(abs(est[:, j]) > Z95 * se[:, j]).sum()}; width {se[:, j].mean() / width[j]:.3f} of plain"
        )
print(f"unseen spread: median {np.median(spreads):.3f}; under 0.05 in {(np.array(spreads) < 0.05).sum()} of {len(spreads)}")
