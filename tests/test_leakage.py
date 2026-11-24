"""No feature may depend on anything recorded at or after its snapshot moment."""

import dataclasses
from datetime import date

import pandas as pd
import pytest

from correlate import example
from correlate.config import StudyError, load_study
from correlate.history import Tables, read_tables
from correlate.panel import build_panel

from .conftest import write_study


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    study = load_study(example.make(tmp_path_factory.mktemp("small"), customers=400, seed=3))
    return study, read_tables(study)


def cut(tables: Tables, at: pd.Timestamp) -> Tables:
    """Throw away every record from `at` on, as if the data had been exported that day."""
    inv = tables.invoices[tables.invoices["due"] < at].copy()
    inv.loc[inv["paid"] >= at, "paid"] = pd.NaT
    return Tables(tables.entities[tables.entities["start"] < at], tables.events[tables.events["time"] < at], inv, tables.outcomes[tables.outcomes["time"] < at])


def test_features_are_the_same_when_the_future_is_deleted(small):
    study, tables = small
    full = build_panel(study, tables, []).rows
    at = pd.Timestamp("2024-06-01")
    s = dataclasses.replace(study, snapshots=dataclasses.replace(study.snapshots, last=date(2024, 4, 15)), test_from=date(2024, 2, 20))
    before = build_panel(s, cut(tables, at), []).rows
    shared = full[full["at"].isin(before["at"])]
    feats = [c for c in before.columns if c not in ("entity", "at", "label", "part")]
    a = shared.sort_values(["at", "entity"]).reset_index(drop=True)[["entity", "at", *feats]]
    b = before.sort_values(["at", "entity"]).reset_index(drop=True)[["entity", "at", *feats]]
    assert len(b) > 500
    pd.testing.assert_frame_equal(a, b)


def test_training_labels_never_reach_into_the_test_period(small):
    study, tables = small
    rows = build_panel(study, tables, []).rows
    horizon = pd.Timedelta(days=study.snapshots.horizon_days)
    test_from = pd.Timestamp(study.test_from)
    assert (rows.loc[rows["part"] == "train", "at"] + horizon <= test_from).all()
    assert (rows.loc[rows["part"] == "test", "at"] >= test_from).all()


def test_entities_need_a_full_lookback_and_leave_after_the_outcome(small):
    study, tables = small
    rows = build_panel(study, tables, []).rows
    start = tables.entities["start"].reindex(rows["entity"]).to_numpy()
    assert ((rows["at"].to_numpy() - start) >= pd.Timedelta(days=study.snapshots.lookback_days)).all()
    first = tables.outcomes.groupby("id")["time"].min()
    left = first.reindex(rows["entity"]).to_numpy()
    assert not (left < rows["at"].to_numpy()).any()


def test_a_horizon_past_the_data_is_refused(tmp_path):
    path = write_study(tmp_path, snapshots={"first": "2024-04-01", "last": "2024-07-01", "every_days": 30, "lookback_days": 60, "horizon_days": 30})
    study = load_study(path)
    with pytest.raises(StudyError, match="runs past the last date"):
        build_panel(study, read_tables(study), [])


def test_late_invoice_is_counted_from_its_due_date_not_its_payment(tmp_path):
    study = load_study(write_study(tmp_path))
    rows = build_panel(study, read_tables(study), []).rows
    first = rows[rows["at"] == rows["at"].min()].set_index("entity")
    assert first.loc["B", "late_invoices"] == 1  # due 15 March, still unpaid on 31 March
    assert first.loc["A", "late_invoices"] == 0  # paid a day early
