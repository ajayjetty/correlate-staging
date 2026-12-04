"""The study file: what to read, what the outcome is, how to cut time, and which cause questions to test.

A study is a JSON file. Paths inside it are relative to the study file. Every field is checked here, and a
problem is reported in plain words with the field's name. Nothing is filled in silently except the defaults
documented in docs/STUDY-FILE.md.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any


class StudyError(ValueError):
    """The study file or the data it points at cannot be used. The message says what and where."""


@dataclass(frozen=True)
class Query:
    """A read-only query on a local SQLite database, used in place of a CSV file."""

    database: Path
    sql: str

    @property
    def name(self) -> str:
        return f"query on {self.database.name}"


@dataclass(frozen=True)
class EntityTable:
    file: Path | Query
    id: str
    start: str
    attributes: dict[str, str]  # column -> "number" or "category"
    tenure: bool = True  # false when the start dates are missing, invented or only roughly known


@dataclass(frozen=True)
class EventTable:
    file: Path | Query
    id: str
    time: str
    kind: str


@dataclass(frozen=True)
class ReadingTable:
    file: Path | Query
    id: str
    time: str
    sensor: str
    value: str


@dataclass(frozen=True)
class InvoiceTable:
    file: Path | Query
    id: str
    due: str
    paid: str
    amount: str


@dataclass(frozen=True)
class Outcome:
    file: Path | Query
    id: str
    time: str
    label: str
    repeats: bool


@dataclass(frozen=True)
class Snapshots:
    first: date
    last: date
    every_days: int
    lookback_days: int
    horizon_days: int


@dataclass(frozen=True)
class CauseQuestion:
    treatment: str
    confounders: tuple[str, ...]
    assumptions: tuple[str, ...]


@dataclass(frozen=True)
class Study:
    name: str
    folder: Path
    entity: EntityTable
    events: EventTable | None
    invoices: InvoiceTable | None
    outcome: Outcome
    snapshots: Snapshots
    test_from: date
    causes: tuple[CauseQuestion, ...]
    packs: tuple[str, ...]
    seed: int = 7
    raw: dict[str, Any] = field(default_factory=dict, compare=False, repr=False)
    readings: ReadingTable | None = None


def _obj(value: Any, where: str) -> dict:
    if not isinstance(value, dict):
        raise StudyError(f"{where}: must be an object {{...}}, got {type(value).__name__}")
    return value


def _strings(value: Any, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise StudyError(f"{where}: must be a list of text values in [...]")
    return tuple(value)


def _need(obj: dict, key: str, where: str) -> Any:
    if key not in obj:
        raise StudyError(f"{where}: '{key}' is missing")
    return obj[key]


def _date(value: Any, where: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as e:
        raise StudyError(f"{where}: '{value}' is not a date in the form YYYY-MM-DD") from e


def _int(value: Any, where: str, low: int) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < low:
        raise StudyError(f"{where}: must be a whole number of at least {low}, got {value!r}")
    return value


def _file(folder: Path, value: Any, where: str) -> Path:
    p = (folder / str(value)).resolve()
    if not p.is_file():
        raise StudyError(f"{where}: file not found: {p}")
    return p


def _source(raw: dict, folder: Path, table: dict, where: str) -> Path | Query:
    if "query" not in table:
        return _file(folder, _need(table, "file", where), f"{where}.file")
    if "file" in table:
        raise StudyError(f"{where}: give 'file' or 'query', not both")
    if not isinstance(table["query"], str):
        raise StudyError(f"{where}.query: must be text")
    return Query(_file(folder, _need(raw, "database", "study"), "database"), table["query"])


def load_study(path: str | Path) -> Study:
    path = Path(path).resolve()
    if not path.is_file():
        raise StudyError(f"study file not found: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        raise StudyError(f"{path.name} is not valid JSON: {e}") from e
    return parse_study(raw, path.parent)


def parse_study(raw: dict, folder: Path) -> Study:
    if not isinstance(raw, dict):
        raise StudyError("the study file must hold one JSON object")
    known = {"name", "entity", "events", "invoices", "outcome", "snapshots", "split", "causes", "packs", "seed", "readings", "database"}
    unknown = sorted(set(raw) - known)
    if unknown:
        raise StudyError(f"unknown field(s) in the study file: {', '.join(unknown)}")

    e = _obj(_need(raw, "entity", "study"), "entity")
    attributes = _obj(e.get("attributes", {}), "entity.attributes")
    for col, kind in attributes.items():
        if kind not in ("number", "category"):
            raise StudyError(f"entity.attributes.{col}: must be 'number' or 'category', got {kind!r}")
    tenure = e.get("tenure", True)
    if not isinstance(tenure, bool):
        raise StudyError("entity.tenure: must be true or false")
    entity = EntityTable(_source(raw, folder, e, "entity"), _need(e, "id", "entity"), _need(e, "start", "entity"), dict(attributes), tenure)

    events = None
    if "events" in raw:
        ev = _obj(raw["events"], "events")
        events = EventTable(_source(raw, folder, ev, "events"), ev.get("id", entity.id), _need(ev, "time", "events"), _need(ev, "kind", "events"))
    invoices = None
    if "invoices" in raw:
        iv = _obj(raw["invoices"], "invoices")
        invoices = InvoiceTable(
            _source(raw, folder, iv, "invoices"),
            iv.get("id", entity.id),
            _need(iv, "due", "invoices"),
            _need(iv, "paid", "invoices"),
            _need(iv, "amount", "invoices"),
        )

    readings = None
    if "readings" in raw:
        rd = _obj(raw["readings"], "readings")
        readings = ReadingTable(
            _source(raw, folder, rd, "readings"),
            rd.get("id", entity.id),
            _need(rd, "time", "readings"),
            _need(rd, "sensor", "readings"),
            _need(rd, "value", "readings"),
        )

    o = _obj(_need(raw, "outcome", "study"), "outcome")
    repeats = o.get("repeats", False)
    if not isinstance(repeats, bool):
        raise StudyError("outcome.repeats: must be true or false")
    outcome = Outcome(
        _source(raw, folder, o, "outcome"),
        o.get("id", entity.id),
        _need(o, "time", "outcome"),
        str(_need(o, "label", "outcome")),
        repeats,
    )

    s = _obj(_need(raw, "snapshots", "study"), "snapshots")
    snaps = Snapshots(
        _date(_need(s, "first", "snapshots"), "snapshots.first"),
        _date(_need(s, "last", "snapshots"), "snapshots.last"),
        _int(_need(s, "every_days", "snapshots"), "snapshots.every_days", 1),
        _int(_need(s, "lookback_days", "snapshots"), "snapshots.lookback_days", 1),
        _int(_need(s, "horizon_days", "snapshots"), "snapshots.horizon_days", 1),
    )
    if snaps.last <= snaps.first:
        raise StudyError("snapshots.last must be after snapshots.first")

    sp = _obj(_need(raw, "split", "study"), "split")
    test_from = _date(_need(sp, "test_from", "split"), "split.test_from")
    if not (snaps.first < test_from <= snaps.last):
        raise StudyError("split.test_from must fall after snapshots.first and on or before snapshots.last")

    causes = []
    if not isinstance(raw.get("causes", []), list):
        raise StudyError("causes: must be a list [...]")
    for i, c in enumerate(raw.get("causes", [])):
        where = f"causes[{i}]"
        c = _obj(c, where)
        assumptions = _strings(_need(c, "assumptions", where), f"{where}.assumptions")
        if not assumptions:
            raise StudyError(f"{where}.assumptions: a cause question needs its assumptions written down")
        causes.append(CauseQuestion(str(_need(c, "treatment", where)), _strings(_need(c, "confounders", where), f"{where}.confounders"), assumptions))

    packs = _strings(raw.get("packs", []), "packs")
    seed = _int(raw.get("seed", 7), "seed", 0)
    return Study(str(raw.get("name", folder.name)), folder, entity, events, invoices, outcome, snaps, test_from, tuple(causes), packs, seed, raw, readings)
