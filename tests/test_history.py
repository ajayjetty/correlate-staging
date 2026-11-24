import pandas as pd
import pytest

from correlate.config import StudyError, load_study
from correlate.history import read_tables, view_before

from .conftest import write_study


def test_unknown_id_in_events_is_refused(tmp_path):
    path = write_study(tmp_path)
    (tmp_path / "e.csv").write_text("id,time,kind\nZ,2024-03-01,login\n")
    with pytest.raises(StudyError, match="not in the entity table"):
        read_tables(load_study(path))


def test_bad_date_is_refused(tmp_path):
    path = write_study(tmp_path)
    (tmp_path / "e.csv").write_text("id,time,kind\nA,yesterday,login\n")
    with pytest.raises(StudyError, match="not dates"):
        read_tables(load_study(path))


def test_missing_column_names_the_columns_there_are(tmp_path):
    path = write_study(tmp_path)
    (tmp_path / "o.csv").write_text("id,when\nB,2024-05-10\n")
    with pytest.raises(StudyError, match="left_on"):
        read_tables(load_study(path))


def test_view_holds_nothing_from_after_the_moment(tmp_path):
    t = read_tables(load_study(write_study(tmp_path)))
    v = view_before(t, pd.Timestamp("2024-04-01"))
    assert (v.events["time"] < v.at).all()
    assert (v.invoices["due"] < v.at).all()
    # B's March invoice was paid on 15 April: on 1 April that payment had not happened yet.
    b = v.invoices[v.invoices["id"] == "B"]
    assert b["paid"].isna().all()
    assert "C" in v.entities.index  # C started on 20 March, before the moment
