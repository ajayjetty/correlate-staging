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
        "errors not clustered by entity",
        "stats.py",
        'cov_type="cluster", cov_kwds={"groups": groups}',
        'cov_type="nonrobust"',
        "tests/test_review_findings.py::test_clustered_errors_widen_when_an_entity_repeats",
    ),
    (
        "the model is fitted on every period",
        "stats.py",
        'f = logit(train["label"].to_numpy(), train[names], train["entity"].to_numpy())',
        'f = logit(rows["label"].to_numpy(), rows[names], rows["entity"].to_numpy())',
        "tests/test_review_findings.py::test_later_period_labels_never_change_the_fitted_model",
    ),
    (
        "the label window includes its last day",
        "panel.py",
        '(tables.outcomes["time"] < t + horizon)',
        '(tables.outcomes["time"] <= t + horizon)',
        "tests/test_review_findings.py::test_the_label_window_excludes_its_last_day",
    ),
    (
        "a future due date counts as known data",
        "panel.py",
        'dates.append(tables.invoices["paid"].max())',
        'dates.append(tables.invoices["due"].max())',
        "tests/test_review_findings.py::test_an_open_invoice_due_in_the_future_does_not_hide_a_horizon_past_the_data",
    ),
    (
        "the subset test averages its runs",
        "causal.py",
        "subset_move = float(np.quantile([abs(v - est) for v in subset], 0.9))",
        "subset_move = abs(float(np.mean(subset)) - est)",
        "tests/test_review_findings.py::test_an_estimate_carried_by_one_entity_fails_the_subset_test",
    ),
    (
        "sensor readings may see the future",
        "history.py",
        'tables.readings[tables.readings["time"] < at]',
        'tables.readings[tables.readings["time"] < at + pd.Timedelta(days=14)]',
        "tests/test_fleet.py::test_readings_features_use_only_the_past",
    ),
    (
        "a link is worded as a cause",
        "report.py",
        "A link, not a cause.",
        "This drives the outcome.",
        "tests/test_demo.py::test_report_charts_are_all_labelled_and_the_page_runs_no_code",
    ),
    (
        "a price change appears from nothing",
        "drivers.py",
        "price = float(((q0s + q1s) / 2 * (p1 - p0)).sum())",
        "price = float((q1s * (p1 - p0)).sum())",
        "tests/test_drivers.py::test_swapping_the_periods_swaps_the_signs",
    ),
    (
        "rows of one order are counted as separate sales",
        "drivers.py",
        'if "order" in d.columns else',
        "if False else",
        "tests/test_drivers.py::test_rows_of_one_order_are_drawn_together",
    ),
    (
        "an empty open day is not flagged",
        "anomaly.py",
        "away = np.log(now / base)",
        "away = now / base - 1",
        "tests/test_anomaly.py::test_an_empty_day_is_flagged_even_when_sales_are_very_uneven",
    ),
    (
        "empty days enter the history",
        "anomaly.py",
        "history = np.where(past > 0, past, np.nan)",
        "history = past",
        "tests/test_anomaly.py::test_a_closure_does_not_widen_the_band_in_the_weeks_after",
    ),
    (
        "the season sees later purchases",
        "value.py",
        'p = purchases[(purchases["time"] >= year) & (purchases["time"] < end)]',
        'p = purchases[purchases["time"] >= year]',
        "tests/test_value.py::test_the_season_clock_runs_faster_in_busy_months_and_sees_only_the_past",
    ),
    (
        "entities from before the records count in the time curve",
        "more.py",
        "used = starts[(starts >= begin.normalize()) & (starts <= end)]",
        "used = starts[starts <= end]",
        "tests/test_demo.py::test_every_further_analysis_is_done_and_shown",
    ),
    (
        "a database query may change or create files",
        "history.py",
        "con.set_authorizer(_only_reading)",
        "pass",
        "tests/test_database.py::test_a_query_can_only_read",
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
