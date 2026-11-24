"""No feature may depend on anything recorded at or after its snapshot moment."""

import dataclasses
from datetime import timedelta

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


def test_features_are_the_same_when_the_future_is_deleted(small):
    """At each of several moments, delete every event and invoice from that moment on (as if exported that day)
    and rebuild: the features at that moment must not change."""
    study, tables = small
    full = build_panel(study, tables, []).rows
    feats = [c for c in full.columns if c not in ("entity", "at", "label", "part")]
    for at in sorted(full["at"].unique())[2::6]:
        at = pd.Timestamp(at)
        inv = tables.invoices[tables.invoices["due"] < at].copy()
        inv.loc[inv["paid"] >= at, "paid"] = pd.NaT
        past = Tables(tables.entities, tables.events[tables.events["time"] < at], inv, tables.outcomes)
        before = build_panel(study, past, []).rows
        a = full[full["at"] == at].sort_values("entity").reset_index(drop=True)[["entity", *feats]]
        b = before[before["at"] == at].sort_values("entity").reset_index(drop=True)[["entity", *feats]]
        assert len(a) > 50
        pd.testing.assert_frame_equal(a, b)


def test_training_labels_never_reach_into_the_test_period(small):
    study, tables = small
    # A split between two snapshot moments, so one moment's outcome window crosses it and must be dropped.
    study = dataclasses.replace(study, test_from=study.test_from + timedelta(days=10))
    panel = build_panel(study, tables, [])
    rows = panel.rows
    assert panel.dropped_gap == 1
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
