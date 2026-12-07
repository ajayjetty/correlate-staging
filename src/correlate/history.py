"""Read the tables once, check them, and hand out views that hold only what was known before a moment.

This is the leakage guard. Every feature, built in or from a pack, is computed from a `View`, and a view is cut
at the snapshot moment before any feature code sees it. Feature code cannot reach a later row because it is
never given one.
"""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .config import Query, Study, StudyError


@dataclass(frozen=True)
class Tables:
    entities: pd.DataFrame  # index: entity id. column "start", attribute columns
    events: pd.DataFrame | None  # columns: id, time, kind
    invoices: pd.DataFrame | None  # columns: id, due, paid (NaT when unpaid), amount
    outcomes: pd.DataFrame  # columns: id, time
    readings: pd.DataFrame | None = None  # columns: id, time, sensor, value


def _only_reading(action: int, *_args) -> int:
    allowed = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY


def _run_query(q: Query, what: str) -> pd.DataFrame:
    """The rows as text, as a CSV would give them. The database is opened read-only, and anything but reading is refused
    (opening it read-only does not by itself stop a query from attaching and creating another file)."""
    try:
        with closing(sqlite3.connect(f"{q.database.as_uri()}?mode=ro", uri=True)) as con:
            con.set_authorizer(_only_reading)
            cur = con.execute(q.sql)
            if cur.description is None:
                raise StudyError(f"{what} ({q.name}): the query gives no rows or columns. It must be one SELECT")
            rows, cols = cur.fetchall(), [c[0] for c in cur.description]
    except (sqlite3.Error, sqlite3.Warning) as e:
        raise StudyError(f"{what} ({q.name}): the query could not be run ({e}). Only reading is allowed, with one SELECT") from e
    if any(isinstance(v, bytes) for r in rows for v in r):
        raise StudyError(f"{what} ({q.name}): a column holds raw bytes, not text or numbers")
    return pd.DataFrame([["" if v is None else str(v) for v in r] for r in rows], columns=cols, dtype=str)


def _read(path: Path | Query, cols: list[str], what: str) -> pd.DataFrame:
    twice = sorted({c for c in cols if cols.count(c) > 1})
    if twice:
        raise StudyError(f"{what}: column(s) {', '.join(twice)} are named for more than one use. Each use needs its own column")
    try:
        df = _run_query(path, what) if isinstance(path, Query) else pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except pd.errors.EmptyDataError as e:
        raise StudyError(f"{what} ({path.name}): the file is empty") from e
    except UnicodeDecodeError as e:
        raise StudyError(f"{what} ({path.name}): the file is not UTF-8 text") from e
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise StudyError(f"{what} ({path.name}): column(s) not found: {', '.join(missing)}. Columns are: {', '.join(df.columns)}")
    return df[cols].copy()


def _times(series: pd.Series, what: str, allow_blank: bool = False) -> pd.Series:
    blank = series.str.strip() == ""
    if blank.any() and not allow_blank:
        raise StudyError(f"{what}: {int(blank.sum())} row(s) have no date")
    # One fixed convention: ISO 8601 (YYYY-MM-DD, with or without a time). A time zone is converted to UTC and then
    # dropped, so every column compares on the same clock. Day-first or month-first dates are refused, never guessed.
    out = pd.to_datetime(series.where(~blank), format="ISO8601", errors="coerce", utc=True).dt.tz_convert(None)
    bad = out.isna() & ~blank
    if bad.any():
        sample = series[bad].iloc[0]
        raise StudyError(f"{what}: {int(bad.sum())} value(s) are not dates in the form YYYY-MM-DD, for example {sample!r}")
    return out


def read_tables(study: Study) -> Tables:
    e = study.entity
    attrs = list(e.attributes)
    ent = _read(e.file, [e.id, e.start, *attrs], "entity table")
    if ent[e.id].duplicated().any():
        raise StudyError(f"entity table: id {ent[e.id][ent[e.id].duplicated()].iloc[0]!r} appears more than once")
    ent["start"] = _times(ent[e.start], f"entity table, column {e.start}")
    for col, kind in e.attributes.items():
        if kind == "number":
            num = pd.to_numeric(ent[col].where(ent[col] != ""), errors="coerce")
            if (num.isna() & (ent[col] != "")).any():
                raise StudyError(f"entity table, column {col}: declared 'number' but holds text")
            ent[col] = num
    entities = ent.set_index(e.id)[["start", *attrs]]
    known = set(entities.index)

    def check_ids(df: pd.DataFrame, what: str) -> None:
        stray = set(df["id"]) - known
        if stray:
            raise StudyError(f"{what}: {len(stray)} id(s) not in the entity table, for example {sorted(stray)[0]!r}")

    events = None
    if study.events:
        ev = study.events
        raw = _read(ev.file, [ev.id, ev.time, ev.kind], "event table")
        events = pd.DataFrame({"id": raw[ev.id], "time": _times(raw[ev.time], f"event table, column {ev.time}"), "kind": raw[ev.kind]})
        check_ids(events, "event table")

    invoices = None
    if study.invoices:
        iv = study.invoices
        raw = _read(iv.file, [iv.id, iv.due, iv.paid, iv.amount], "invoice table")
        amount = pd.to_numeric(raw[iv.amount], errors="coerce")
        if amount.isna().any():
            raise StudyError(f"invoice table, column {iv.amount}: {int(amount.isna().sum())} value(s) are not numbers")
        invoices = pd.DataFrame(
            {
                "id": raw[iv.id],
                "due": _times(raw[iv.due], f"invoice table, column {iv.due}"),
                "paid": _times(raw[iv.paid], f"invoice table, column {iv.paid}", allow_blank=True),
                "amount": amount,
            }
        )
        check_ids(invoices, "invoice table")

    o = study.outcome
    raw = _read(o.file, [o.id, o.time], "outcome table")
    outcomes = pd.DataFrame({"id": raw[o.id], "time": _times(raw[o.time], f"outcome table, column {o.time}")})
    check_ids(outcomes, "outcome table")
    early = outcomes["time"] < entities["start"].reindex(outcomes["id"]).to_numpy()
    if early.any():
        row = outcomes[early].iloc[0]
        raise StudyError(f"outcome table: {int(early.sum())} outcome(s) are dated before the entity started, for example {row['id']!r} on {row['time'].date()}")
    readings = None
    if study.readings:
        rd = study.readings
        raw = _read(rd.file, [rd.id, rd.time, rd.sensor, rd.value], "readings table")
        value = pd.to_numeric(raw[rd.value], errors="coerce")
        if value.isna().any():
            raise StudyError(f"readings table, column {rd.value}: {int(value.isna().sum())} value(s) are not numbers")
        readings = pd.DataFrame({"id": raw[rd.id], "time": _times(raw[rd.time], f"readings table, column {rd.time}"), "sensor": raw[rd.sensor], "value": value})
        check_ids(readings, "readings table")
    return Tables(entities, events, invoices, outcomes, readings)


@dataclass(frozen=True)
class View:
    """Everything known strictly before `at`. Feature code receives only this."""

    at: pd.Timestamp
    entities: pd.DataFrame  # only entities that had started before `at`
    events: pd.DataFrame | None
    invoices: pd.DataFrame | None  # `paid` is blanked when the payment happened at or after `at`
    readings: pd.DataFrame | None = None


def view_before(tables: Tables, at: pd.Timestamp) -> View:
    ents = tables.entities[tables.entities["start"] < at]
    events = None if tables.events is None else tables.events[tables.events["time"] < at]
    invoices = None
    if tables.invoices is not None:
        inv = tables.invoices[tables.invoices["due"] < at].copy()
        # A payment made later is not known yet: at `at`, that invoice is simply unpaid.
        inv.loc[inv["paid"] >= at, "paid"] = pd.NaT
        invoices = inv
    readings = None if tables.readings is None else tables.readings[tables.readings["time"] < at]
    return View(at, ents, events, invoices, readings)
