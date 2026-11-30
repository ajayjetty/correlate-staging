"""Tenure can be left out; a cohort, outcome or attribute chosen with future records is found by two exports."""

import dataclasses
import json
import shutil

import pandas as pd
import pytest

from correlate import example
from correlate.audit import clean, compare_cut
from correlate.cli import main
from correlate.config import StudyError, load_study
from correlate.history import read_tables
from correlate.panel import build_panel

from .conftest import write_study

CUT = pd.Timestamp("2025-01-20")  # 25 steps of 30 days


def test_tenure_is_on_by_default_and_can_be_left_out(tmp_path):
    study = load_study(write_study(tmp_path))
    on = build_panel(study, read_tables(study), []).rows
    off_study = dataclasses.replace(study, entity=dataclasses.replace(study.entity, tenure=False))
    off = build_panel(off_study, read_tables(off_study), []).rows
    assert "tenure_days" in on.columns and "tenure_days" not in off.columns
    pd.testing.assert_frame_equal(on.drop(columns="tenure_days"), off)


def test_tenure_in_the_study_file_is_read_and_checked(tmp_path):
    ent = {"file": "c.csv", "id": "id", "start": "start", "attributes": {}}
    assert load_study(write_study(tmp_path, entity={**ent, "tenure": False})).entity.tenure is False
    with pytest.raises(StudyError, match="true or false"):
        load_study(write_study(tmp_path, entity={**ent, "tenure": "no"}))


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    return example.make(tmp_path_factory.mktemp("full"), customers=400, seed=5).parent


def prepare(full, to, cut=None, how=None):
    """Cut the raw tables at `cut`, then apply a preparation `how`."""
    shutil.copytree(full, to)
    for file, col in (("events.csv", "time"), ("cancellations.csv", "left_on"), ("invoices.csv", "due_date")):
        d = pd.read_csv(to / file, dtype=str, keep_default_na=False)
        if cut is not None:
            d = d[d[col] < str(cut.date())].copy()
            if file == "invoices.csv":
                d.loc[d["paid_date"] >= str(cut.date()), "paid_date"] = ""
        d.to_csv(to / file, index=False)
    if how:
        how(to)
    return load_study(to / "study.json")


def only_repeaters(folder):
    """Counts only customers seen often enough in the whole file: chosen with records after the snapshot."""
    ev = pd.read_csv(folder / "events.csv")
    n = ev[ev["kind"] == "login"].groupby("customer_id").size()
    c = pd.read_csv(folder / "customers.csv")
    c = c[c["customer_id"].isin(n[n >= 300].index)]
    c.to_csv(folder / "customers.csv", index=False)
    for f in ("events.csv", "cancellations.csv", "invoices.csv"):
        d = pd.read_csv(folder / f, dtype=str, keep_default_na=False)
        d[d["customer_id"].isin(c["customer_id"])].to_csv(folder / f, index=False)


def last_seen_is_leaving(folder):
    """Outcome dated at the last login, whoever came back later or not."""
    ev = pd.read_csv(folder / "events.csv")
    last = ev[ev["kind"] == "login"].groupby("customer_id")["time"].max().reset_index(name="left_on")
    last.to_csv(folder / "cancellations.csv", index=False)


def latest_seats(folder):
    """An attribute that is today's value, not the value at the time."""
    ev = pd.read_csv(folder / "events.csv")
    n = ev.groupby("customer_id").size()
    c = pd.read_csv(folder / "customers.csv")
    c["seats"] = c["customer_id"].map(n).fillna(0).astype(int)
    c.to_csv(folder / "customers.csv", index=False)


def test_an_honest_preparation_shows_no_difference(full, tmp_path):
    r = compare_cut(prepare(full, tmp_path / "a", CUT), prepare(full, tmp_path / "b"), CUT)
    assert len(r) >= 15 and sum(x["full"] for x in r) > 1000
    assert clean(r)


@pytest.mark.parametrize("how,field", [(only_repeaters, "only_full"), (last_seen_is_leaving, "labels_differ"), (latest_seats, "features_differ")])
def test_a_preparation_that_uses_the_future_is_found(full, tmp_path, how, field):
    r = compare_cut(prepare(full, tmp_path / "a", CUT, how), prepare(full, tmp_path / "b", None, how), CUT)
    assert any(x[field] for x in r)


def test_one_export_alone_cannot_show_it(full, tmp_path):
    """The limit, kept as a test: a future-chosen cohort builds without complaint."""
    study = prepare(full, tmp_path / "b", None, only_repeaters)
    assert len(build_panel(study, read_tables(study), []).rows) > 100


def test_the_command_exits_1_on_a_difference_and_refuses_an_uncut_export(full, tmp_path, capsys):
    a, b = tmp_path / "a", tmp_path / "b"
    prepare(full, a, CUT, only_repeaters)
    prepare(full, b, None, only_repeaters)
    args = ["compare-cut", str(a / "study.json"), str(b / "study.json"), "--cut", str(CUT.date())]
    assert main(args) == 1
    assert "use the future" in capsys.readouterr().out
    assert main(["compare-cut", str(b / "study.json"), str(b / "study.json"), "--cut", str(CUT.date())]) == 2
    raw = json.loads((b / "study.json").read_text())
    raw["packs"] = ["x"]
    (b / "study.json").write_text(json.dumps(raw))
    assert main(args) == 2


def test_with_a_placeholder_start_tenure_is_only_calendar_time_and_can_be_left_out(tmp_path):
    """Every start is the same day. The outcome rate climbs through training, then drops back: tenure carries the climb on."""
    import numpy as np

    from correlate import stats

    rng = np.random.default_rng(0)
    ids = [f"E{i}" for i in range(400)]
    days = [pd.Timestamp("2024-01-01") + pd.Timedelta(days=30 * k) for k in range(12)]
    out, ev = [], []
    for k, d in enumerate(days):
        rate = 0.05 + 0.04 * k if k < 8 else 0.10
        for i in ids:
            ev += [(i, d - pd.Timedelta(days=5), "use")] * int(rng.integers(0, 3))
            if rng.random() < rate:
                out.append((i, d + pd.Timedelta(days=3)))
    pd.DataFrame({"id": ids, "start": "2020-01-01"}).to_csv(tmp_path / "c.csv", index=False)
    pd.DataFrame(ev + [("E0", days[-1] + pd.Timedelta(days=40), "use")], columns=["id", "time", "kind"]).to_csv(tmp_path / "e.csv", index=False)
    pd.DataFrame(out, columns=["id", "t"]).to_csv(tmp_path / "o.csv", index=False)
    raw = {
        "entity": {"file": "c.csv", "id": "id", "start": "start"},
        "events": {"file": "e.csv", "time": "time", "kind": "kind"},
        "outcome": {"file": "o.csv", "time": "t", "label": "late", "repeats": True},
        "snapshots": {"first": "2024-01-01", "last": str(days[-1].date()), "every_days": 30, "lookback_days": 30, "horizon_days": 30},
        "split": {"test_from": str(days[8].date())},
    }
    gap = {}
    for tenure in (True, False):
        raw["entity"]["tenure"] = tenure
        (tmp_path / "s.json").write_text(json.dumps(raw))
        study = load_study(tmp_path / "s.json")
        rows = build_panel(study, read_tables(study), []).rows
        names = [c for c in rows.columns if c not in ("entity", "at", "label", "part")]
        assert ("tenure_days" in names) is tenure
        test = rows[rows["part"] == "test"]
        gap[tenure] = abs(stats.predict(stats.adjusted(rows, names)["coef"], test).mean() - test["label"].mean())
    assert gap[False] < gap[True] / 2
