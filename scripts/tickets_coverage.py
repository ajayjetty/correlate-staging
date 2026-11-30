"""docs/V2-CRITERIA.md: support tickets only, seeds 9001 to 9300."""

import tempfile

import numpy as np

from correlate import example, stats
from correlate.config import load_study
from correlate.history import read_tables
from correlate.panel import build_panel, usable_features

r = []
for seed in range(9001, 9301):
    with tempfile.TemporaryDirectory() as tmp:
        study = load_study(example.make(tmp, seed=seed))
        panel = build_panel(study, read_tables(study), [])
    d = panel.rows[panel.rows["part"] == "train"]
    f = stats.logit(d["label"].to_numpy(), d[[x.name for x in usable_features(panel)]], d["entity"].to_numpy())
    r.append((f.coef["support_ticket_count"], f.se["support_ticket_count"]))
a = np.array(r)
cov = int((abs(a[:, 0] - 0.35) <= 1.96 * a[:, 1]).sum())
print(
    f"bias {a[:, 0].mean() - 0.35:+.4f} (se {a[:, 0].std(ddof=1) / 300**0.5:.4f}); spread ratio {a[:, 0].std(ddof=1) / a[:, 1].mean():.3f}; covered {cov} of 300"
)
