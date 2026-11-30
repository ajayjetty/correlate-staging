"""One test per defect found by the adversarial review of 2026-11-24. Not each was run against the old code; scripts/break_check.py proves ten of the rules can fail."""

import json

import numpy as np
import pandas as pd
import pytest

from correlate import packs, stats
from correlate.causal import test_cause as run_cause
from correlate.config import CauseQuestion, StudyError, load_study
from correlate.features import FeatureBuilder, invoice_features
from correlate.history import Tables, read_tables, view_before
from correlate.panel import build_panel

from .conftest import write_study


def edit(path, fn):
    raw = json.loads(path.read_text())
    fn(raw)
    path.write_text(json.dumps(raw))


# Leakage and dates


def test_an_open_invoice_due_in_the_future_does_not_hide_a_horizon_past_the_data(tmp_path):
    path = write_study(tmp_path)
    edit(path, lambda r: r["snapshots"].update(last="2024-06-01"))
    with open(tmp_path / "i.csv", "a") as f:
        f.write("A,2025-06-30,,10\n")
    study = load_study(path)
    with pytest.raises(StudyError, match="runs past the last date"):
        build_panel(study, read_tables(study), [])


def test_dates_with_a_time_zone_or_a_time_are_read_on_one_clock(tmp_path):
    path = write_study(tmp_path)
    (tmp_path / "e.csv").write_text("id,time,kind\nA,2024-03-01T00:00:00Z,login\nA,2024-04-10 09:30,login\nC,2024-06-01T02:00:00+02:00,login\n")
    t = read_tables(load_study(path))
    assert str(t.events["time"].dt.tz) == "None"
    assert t.events["time"].iloc[2] == pd.Timestamp("2024-06-01 00:00")


def test_day_first_dates_are_refused_not_guessed(tmp_path):
    path = write_study(tmp_path)
    (tmp_path / "o.csv").write_text("id,left_on\nB,10/04/2024\n")
    with pytest.raises(StudyError, match="YYYY-MM-DD"):
        read_tables(load_study(path))


def test_paid_on_the_due_day_is_on_time_whatever_the_hour():
    ent = pd.DataFrame({"start": pd.to_datetime(["2024-01-01", "2024-01-01"])}, index=["A", "B"])
    inv = pd.DataFrame(
        {
            "id": ["A", "B"],
            "due": pd.to_datetime(["2024-02-10", "2024-02-10"]),
            "paid": pd.to_datetime(["2024-02-10 09:30", "2024-02-11"], format="ISO8601"),
            "amount": [1.0, 1.0],
        }
    )
    out = pd.DataFrame({"id": [], "time": pd.to_datetime([])})
    f = invoice_features(view_before(Tables(ent, None, inv, out), pd.Timestamp("2024-03-01")), pd.Timedelta(days=60))
    assert f.loc["A", "late_invoices"] == 0
    assert f.loc["B", "late_invoices"] == 1


def test_an_outcome_before_the_entity_started_is_refused(tmp_path):
    path = write_study(tmp_path)
    (tmp_path / "o.csv").write_text("id,left_on\nC,2024-02-01\n")
    with pytest.raises(StudyError, match="before the entity started"):
        read_tables(load_study(path))


# Files and the study file


def test_an_empty_csv_is_refused_in_words(tmp_path):
    path = write_study(tmp_path)
    (tmp_path / "e.csv").write_text("")
    with pytest.raises(StudyError, match="the file is empty"):
        read_tables(load_study(path))


def test_files_saved_with_a_byte_order_mark_are_read(tmp_path):
    path = write_study(tmp_path)
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())
    c = tmp_path / "c.csv"
    c.write_bytes(b"\xef\xbb\xbf" + c.read_bytes())
    assert "A" in read_tables(load_study(path)).entities.index


def test_assumptions_written_as_one_string_are_refused(tmp_path):
    path = write_study(tmp_path, causes=[{"treatment": "x", "confounders": [], "assumptions": "random"}])
    with pytest.raises(StudyError, match="list of text"):
        load_study(path)


@pytest.mark.parametrize("field", ["entity", "outcome", "snapshots", "split"])
def test_a_field_of_the_wrong_kind_is_refused_by_name(tmp_path, field):
    path = write_study(tmp_path)
    edit(path, lambda r: r.update({field: "oops"}))
    with pytest.raises(StudyError, match=f"{field}: must be an object"):
        load_study(path)


# Packs


def _pack(build):
    return {"p": packs.Pack("p", "test", (FeatureBuilder("b", "b", build),))}


def _run_pack(tmp_path, registry):
    study = load_study(write_study(tmp_path, packs=["p"]))
    return build_panel(study, read_tables(study), packs.load(study.packs, registry))


def test_a_pack_returning_duplicate_rows_is_refused(tmp_path):
    def build(view, lookback):
        idx = view.entities.index
        return pd.DataFrame({"p.x": 1.0}, index=idx.append(idx[:1]))

    with pytest.raises(StudyError, match="exactly one row per entity"):
        _run_pack(tmp_path, _pack(build))


def test_a_pack_returning_infinity_is_refused(tmp_path):
    def build(view, lookback):
        return pd.DataFrame({"p.x": np.inf}, index=view.entities.index)

    with pytest.raises(StudyError, match="infinite"):
        _run_pack(tmp_path, _pack(build))


def test_two_builders_making_the_same_column_are_refused(tmp_path):
    def build(view, lookback):
        return pd.DataFrame({"p.x": 1.0}, index=view.entities.index)

    reg = {"p": packs.Pack("p", "t", (FeatureBuilder("a", "a", build), FeatureBuilder("b", "b", build)))}
    with pytest.raises(StudyError, match="already made"):
        _run_pack(tmp_path, reg)


# Statistics


def test_too_few_outcomes_are_refused_with_the_count():
    rows = pd.DataFrame({"part": ["train"] * 50 + ["test"] * 50, "label": [1] * 3 + [0] * 47 + [1] * 20 + [0] * 30})
    with pytest.raises(StudyError, match="has 3 outcome row"):
        stats.check_enough(rows)


def panel_rows(n=4000, seed=0, flip_test=False):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    yes = rng.integers(0, 2, n).astype(float)
    part = np.where(np.arange(n) < n // 2, "train", "test")
    sign = np.where((part == "test") & flip_test, -1.0, 1.0)
    y = (rng.random(n) < 1 / (1 + np.exp(-(-1 + 0.8 * sign * x + 0.7 * yes)))).astype(int)
    return pd.DataFrame({"entity": np.arange(n) // 2, "part": part, "label": y, "x": x, "yes": yes})


def test_a_yes_no_feature_is_compared_yes_against_no():
    a = {r["feature"]: r for r in stats.associations(panel_rows(), ["x", "yes"])}
    assert a["yes"]["yes_no"] and a["yes"]["sd"] == 1.0
    assert abs(np.log(a["yes"]["train"]["odds_ratio_per_sd"]) - 0.7) < 0.25
    assert not a["x"]["yes_no"]


def test_a_link_that_reverses_in_the_later_period_does_not_hold_up():
    a = {r["feature"]: r for r in stats.associations(panel_rows(flip_test=True), ["x", "yes"])}
    assert a["x"]["test"]["p"] < 0.05 and a["x"]["test"]["odds_ratio_per_sd"] < 1
    assert a["x"]["verdict"] == "seen in training only"


def test_clustered_errors_widen_when_an_entity_repeats():
    rng = np.random.default_rng(1)
    base = 300
    x = np.repeat(rng.normal(size=base), 20)
    y = np.repeat((rng.random(base) < 0.4).astype(int), 20)
    ent = np.repeat(np.arange(base), 20)
    clustered = stats.logit(y, pd.DataFrame({"x": x}), ent).se["x"]
    naive = stats.logit(y, pd.DataFrame({"x": x}), np.arange(len(x))).se["x"]
    assert clustered > 3 * naive


def test_later_period_labels_never_change_the_fitted_model():
    rows = panel_rows()
    flipped = rows.copy()
    flipped.loc[flipped["part"] == "test", "label"] = 1 - flipped.loc[flipped["part"] == "test", "label"]
    pd.testing.assert_series_equal(stats.adjusted(rows, ["x", "yes"])["coef"], stats.adjusted(flipped, ["x", "yes"])["coef"])
    p = stats.prediction(flipped, ["x", "yes"], stats.adjusted(rows, ["x", "yes"])["coef"], seed=1, reps=20)
    assert p["test_rows"] == 2000
    assert p["test_rate"] == flipped.loc[flipped["part"] == "test", "label"].mean()


def test_a_feature_that_copies_the_outcome_is_flagged():
    rows = panel_rows()
    rows["copy"] = rows["label"].astype(float)
    p = stats.prediction(rows, ["x", "copy"], stats.adjusted(rows, ["x"])["coef"], seed=1, reps=20)
    assert p["suspicious_features"] == ["copy"]


def test_adjusted_p_values_never_pass_one():
    assert stats.bh(np.array([0.9, 0.95, 0.99])).max() <= 1.0


def test_the_label_window_excludes_its_last_day(tmp_path):
    path = write_study(tmp_path)
    # B leaves exactly 30 days after the 1 April snapshot: that is outside [t, t + 30 days), so B's label there is 0.
    (tmp_path / "o.csv").write_text("id,left_on\nD,2024-04-15\nB,2024-05-01\n")
    study = load_study(path)
    rows = build_panel(study, read_tables(study), []).rows
    at = rows.set_index(["at", "entity"])["label"]
    assert at[(pd.Timestamp("2024-04-01"), "B")] == 0
    assert at[(pd.Timestamp("2024-04-01"), "D")] == 1
    assert at[(pd.Timestamp("2024-05-01"), "B")] == 1


# Cause tests can fail


def test_an_estimate_carried_by_one_entity_fails_the_subset_test():
    """Judged run by run, dropping that entity in some samples moves the estimate too far. The old rule averaged the
    20 runs, and the average stayed close enough to pass."""
    rng = np.random.default_rng(3)
    rows = []
    for e in range(300):
        n = 3000 if e == 0 else 10
        t = rng.integers(0, 2, n).astype(float)
        effect = 3.0 if e == 0 else 0.0
        y = (rng.random(n) < 1 / (1 + np.exp(-(-1.5 + effect * t)))).astype(int)
        rows.append(pd.DataFrame({"entity": e, "label": y, "t": t, "z": rng.normal(size=n)}))
    df = pd.concat(rows, ignore_index=True)
    r = run_cause(df, CauseQuestion("t", ("z",), ("a",)), ["t", "z"], seed=1, sims=20)
    subset = next(x for x in r["tests"] if x["name"] == "80 percent of entities")
    assert not subset["passed"]
    assert r["verdict"] == "not tested for cause"
