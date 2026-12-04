"""Row 12 against docs/V2-CRITERIA.md."""

import tempfile

import numpy as np

from correlate import stats
from correlate.config import load_study
from correlate.example_fleet import make
from correlate.history import read_tables
from correlate.panel import build_panel, usable_features


def main():
    held = {"vibration_mean": 0, "temperature_change": 0}
    clean = {"humidity_mean": 0, "humidity_change": 0}
    share = []
    for seed in range(22001, 22051):
        with tempfile.TemporaryDirectory() as tmp:
            path, truth = make(tmp, seed=seed)
            study = load_study(path)
            panel = build_panel(study, read_tables(study), [])
        rows = panel.rows
        names = [f.name for f in usable_features(panel)]
        a = {x["feature"]: x for x in stats.associations(rows, names)}
        for k in held:
            held[k] += a[k]["verdict"] == "held up in the later period" and a[k]["direction"] == "higher"
        for k in clean:
            clean[k] += a[k]["verdict"] != "held up in the later period"
        test = rows[rows["part"] == "test"].merge(truth, on=["entity", "at"])
        test["pred"] = stats.predict(stats.adjusted(rows, names)["coef"], test)
        k = len(test) // 10
        share.append(test.nlargest(k, "pred")["label"].sum() / max(test.nlargest(k, "true_chance")["label"].sum(), 1))
    print("held up", held, "placebo clean", clean, f"ranking: {np.mean(share):.3f} of what the true chance catches (50 data sets)")
    print("PASS" if min(held.values()) >= 45 and min(clean.values()) >= 47 and np.mean(share) >= 0.8 else "FAIL")


if __name__ == "__main__":
    main()
