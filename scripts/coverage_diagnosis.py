"""docs/V2-CRITERIA.md: is the shortfall bias or too-small errors? Made-up data only.

Usage: python scripts/coverage_diagnosis.py [first_seed] [hidden_effect]
"""

import sys
import tempfile

import numpy as np

from correlate import causal, example, stats
from correlate.config import load_study
from correlate.history import read_tables
from correlate.panel import build_panel, usable_features

TERMS = {"support_ticket_count": 0.35, "late_invoices": 0.80, "plan=basic": 0.50, "discount (cause)": -0.70}


def hidden(seed: int, n: int = 3000) -> np.ndarray:
    """The generator's own draws, repeated in order up to the hidden trait."""
    rng = np.random.default_rng(seed)
    rng.integers(0, 18, size=n)
    rng.integers(0, example.STEP, size=n)
    rng.random(n)
    rng.integers(1, 40, size=n)
    rng.choice(["north", "south", "east", "west"], size=n)
    return rng.normal(size=n)


res = {False: [], True: []}

FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
HIDDEN = float(sys.argv[2]) if len(sys.argv) > 2 else 0.6
for seed in range(FIRST, FIRST + 100):
    with tempfile.TemporaryDirectory() as tmp:
        study = load_study(example.make(tmp, seed=seed, hidden=HIDDEN))
        panel = build_panel(study, read_tables(study), [])
    rows = panel.rows.copy()
    rows["u"] = hidden(seed)[rows["entity"].str[1:].astype(int)]
    rows["t"] = (rows["discount_offer_count"] > 0).astype(float)
    base = [f.name for f in usable_features(panel)]
    train = rows[rows["part"] == "train"]
    for oracle in (False, True):
        x = [*base, "u"] if oracle else base
        f = stats.logit(train["label"].to_numpy(), train[x], train["entity"].to_numpy())
        conf = list(study.causes[0].confounders) + (["u"] if oracle else [])
        b, s, _ = causal._fit(rows, "t", conf)
        res[oracle].append([(f.coef[k], f.se[k]) for k in list(TERMS)[:3]] + [(b, s)])
for oracle, name in ((False, "as reported"), (True, "oracle: hidden trait in the model")):
    a = np.array(res[oracle])
    print(name)
    for j, (k, true) in enumerate(TERMS.items()):
        est, se = a[:, j, 0], a[:, j, 1]
        sd = est.std(ddof=1)
        print(
            f"  {k}: bias {est.mean() - true:+.4f} (se {sd / 10:.4f}); spread ratio {sd / se.mean():.3f}; covered {int((abs(est - true) <= 1.96 * se).sum())} of 100"
        )

for oracle in (False, True):
    a = np.array(res[oracle])
    print("pooled covered", int(sum((abs(a[:, j, 0] - t) <= 1.96 * a[:, j, 1]).sum() for j, t in enumerate(TERMS.values()))), "of 400")
