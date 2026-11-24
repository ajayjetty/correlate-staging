"""Tests can fail: break the code on purpose, one place at a time, and check a named test goes red.

Usage: python scripts/break_check.py
Each break is applied to a copy of `src` in a temporary folder; the working tree is never changed.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BREAKS = [
    (
        "features may see the future",
        "history.py",
        'tables.events["time"] < at',
        'tables.events["time"] < at + pd.Timedelta(days=45)',
        "tests/test_leakage.py::test_features_are_the_same_when_the_future_is_deleted",
    ),
    (
        "training labels may cross the split",
        "panel.py",
        "if t + horizon > test_from and t < test_from:",
        "if False:",
        "tests/test_leakage.py::test_training_labels_never_reach_into_the_test_period",
    ),
    (
        "no adjustment for many tests",
        "stats.py",
        "adj = np.minimum.accumulate(ranked[::-1])[::-1]",
        "adj = p[order]",
        "tests/test_stats.py::test_benjamini_hochberg_matches_hand_worked_values",
    ),
    (
        "the placebo is not shuffled",
        "causal.py",
        "d[t] = rng.permutation(d[t].to_numpy())",
        "d[t] = d[t]",
        "tests/test_causal.py::test_a_planted_cause_is_recovered_and_survives",
    ),
    (
        "a link is worded as a cause",
        "report.py",
        "A link, not a cause.",
        "This drives the outcome.",
        "tests/test_demo.py::test_report_charts_are_all_labelled_and_the_page_runs_no_code",
    ),
]

failed = 0
for name, file, old, new, test in BREAKS:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "src"
        shutil.copytree(ROOT / "src", src)
        target = src / "correlate" / file
        text = target.read_text()
        assert old in text, f"break '{name}': text not found in {file}"
        target.write_text(text.replace(old, new, 1))
        res = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test],
            cwd=ROOT,
            env={**__import__("os").environ, "PYTHONPATH": str(src)},
            capture_output=True,
            text=True,
        )
    red = res.returncode != 0
    failed += not red
    print(f"{'RED (good)' if red else 'STILL GREEN (bad)'}  {name}  ->  {test}")
print(f"{len(BREAKS) - failed} of {len(BREAKS)} breaks were caught.")
sys.exit(1 if failed else 0)
