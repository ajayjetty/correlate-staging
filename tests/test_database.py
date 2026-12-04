"""A study can read its tables from a local database, and can only read."""

import json
import sqlite3

import pandas as pd
import pytest

from correlate.config import StudyError, load_study
from correlate.history import read_tables

from .conftest import write_study


def in_database(folder, entity_sql="SELECT * FROM c"):
    """The tiny study again, with every table moved into a database and the CSV files deleted."""
    path = write_study(folder)
    raw = json.loads(path.read_text())
    with sqlite3.connect(folder / "records.db") as con:
        for part in ("entity", "events", "invoices", "outcome"):
            csv = folder / raw[part].pop("file")
            pd.read_csv(csv).to_sql(csv.stem, con, index=False)
            csv.unlink()
            raw[part]["query"] = f"SELECT * FROM {csv.stem}"
    con.close()
    raw["entity"]["query"] = entity_sql
    raw["database"] = "records.db"
    path.write_text(json.dumps(raw))
    return path


def test_a_database_gives_the_same_tables_as_csv_files(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    csv = read_tables(load_study(write_study(tmp_path / "a")))
    db = read_tables(load_study(in_database(tmp_path / "b")))
    for name in ("entities", "events", "invoices", "outcomes"):
        pd.testing.assert_frame_equal(getattr(csv, name), getattr(db, name))


@pytest.mark.parametrize(
    "sql", ["DELETE FROM c", "DROP TABLE c", "ATTACH DATABASE '{made}' AS other", "PRAGMA user_version = 5", "SELECT 1; DELETE FROM c", "SELECT nothing FROM c"]
)
def test_a_query_can_only_read(tmp_path, sql):
    made = tmp_path / "made.db"
    path = in_database(tmp_path, sql.format(made=made))
    before = (tmp_path / "records.db").read_bytes()
    with pytest.raises(StudyError, match="could not be run"):
        read_tables(load_study(path))
    assert (tmp_path / "records.db").read_bytes() == before and not made.exists()


def test_a_table_needs_one_source(tmp_path):
    path = in_database(tmp_path)
    raw = json.loads(path.read_text())
    raw["entity"]["file"] = "c.csv"
    path.write_text(json.dumps(raw))
    with pytest.raises(StudyError, match="not both"):
        load_study(path)
    del raw["entity"]["file"], raw["database"]
    path.write_text(json.dumps(raw))
    with pytest.raises(StudyError, match="'database' is missing"):
        load_study(path)
