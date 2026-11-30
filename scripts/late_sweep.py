"""Task 25 against docs/V2-CRITERIA.md."""

import tempfile

from correlate import stats
from correlate.config import load_study
from correlate.example_late import PLANTED, make
from correlate.history import read_tables
from correlate.panel import build_panel, usable_features

K = 100
found, cov, chat = dict.fromkeys(PLANTED, 0), dict.fromkeys(PLANTED, 0), 0
for seed in range(16001, 16001 + K):
    with tempfile.TemporaryDirectory() as tmp:
        study = load_study(make(tmp, seed=seed))
        panel = build_panel(study, read_tables(study), [])
    names = [f.name for f in usable_features(panel)]
    terms = stats.adjusted(panel.rows, names)["terms"]
    for n, v in PLANTED.items():
        found[n] += terms[n]["low_per_unit"] > 0
        cov[n] += terms[n]["low_per_unit"] <= v <= terms[n]["high_per_unit"]
    a = {x["feature"]: x for x in stats.associations(panel.rows, names)}
    chat += a["chat_count"]["verdict"] != "held up in the later period"
print("found", found, "covered", cov, "chat not held up", chat, "of", K)
print("PASS" if min(found.values()) >= 95 and min(cov.values()) >= 91 and chat >= 95 else "FAIL")
