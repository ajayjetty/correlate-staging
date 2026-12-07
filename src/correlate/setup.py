"""A page on this computer for making a study file: pick the files, the columns and the dates, see how the records will
be cut, then save. Plain forms, no scripts. Nothing leaves the computer.

Columns are suggested from what they hold (dates, numbers, repeated text, ids found in the main table), never from the
words in their names.
"""

from __future__ import annotations

import json
import secrets
from html import escape
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pandas as pd

from .config import StudyError, parse_study
from .report import CSS
from .run import describe_cut

# table -> (what it is, required, columns it needs)
TABLES = {
    "entity": ("One row per customer, account or machine", True, {"id": "Id", "start": "Start date"}),
    "outcome": ("One row each time the outcome happened", True, {"id": "Id", "time": "Date it happened"}),
    "events": ("Dated events, such as logins or calls", False, {"id": "Id", "time": "Date", "kind": "Kind of event"}),
    "invoices": ("Invoices", False, {"id": "Id", "due": "Due date", "paid": "Paid date", "amount": "Amount"}),
    "readings": ("Readings over time, such as a sensor or a score", False, {"id": "Id", "time": "Date", "sensor": "What was measured", "value": "Value"}),
}
DAYS = {
    "every_days": ("Days between snapshots", "30"),
    "lookback_days": ("Days of history to look back on", "90"),
    "horizon_days": ("Days ahead to look for the outcome", "30"),
}
DATES = {"snapshots.first": "First snapshot", "snapshots.last": "Last snapshot", "split.test_from": "Keep for testing from"}
MOST_LEVELS = 20  # text with more different values than this is not suggested as a category


def _table(folder: Path, name: str) -> pd.DataFrame:
    """Only a CSV file listed on the page can be read, so a request cannot reach outside the folder."""
    if name not in csv_files(folder):
        raise StudyError(f"'{name}' is not a CSV file in this folder")
    try:
        return pd.read_csv(folder / name, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as e:
        raise StudyError(f"{name} could not be read as a CSV file ({e})") from e


def csv_files(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir() if p.is_file() and p.suffix.lower() == ".csv")


def _dates(col: pd.Series) -> pd.Series:
    return pd.to_datetime(col.where(col.str.strip() != ""), format="ISO8601", errors="coerce", utc=True).dt.tz_convert(None)


def _holds(col: pd.Series) -> str:
    """What a column holds: "number", "date" or "text"."""
    filled = col[col.str.strip() != ""]
    if filled.empty:
        return "text"
    if pd.to_numeric(filled, errors="coerce").notna().all():
        return "number"
    return "date" if _dates(filled).notna().all() else "text"


def suggest(files: dict[str, pd.DataFrame]) -> dict[str, str]:
    """Form field -> column, from what the columns hold."""
    out: dict[str, str] = {}
    main = files["entity"]
    holds = {t: {c: _holds(d[c]) for c in d.columns} for t, d in files.items()}
    unique = [c for c in main.columns if main[c].is_unique and (main[c].str.strip() != "").all() and holds["entity"][c] != "date"]
    ids = set(main[unique[0]]) if unique else set()
    for t, d in files.items():
        left = list(d.columns)

        def take(field: str, found: list[str], t: str = t, left: list[str] = left, out: dict[str, str] = out) -> None:
            if found:
                out[f"{t}.{field}"] = found[0]
                left.remove(found[0])

        take("id", unique if t == "entity" else [c for c in left if ids and set(d[c]) <= ids])
        dates = [c for c in left if holds[t][c] == "date"]
        if t == "invoices":
            # A payment date can be blank (not paid yet); a due date cannot.
            take("due", sorted(dates, key=lambda c: (d[c].str.strip() == "").any()))
            take("paid", [c for c in dates if c in left])
        else:
            take("start" if t == "entity" else "time", dates)
        numbers = [c for c in left if holds[t][c] == "number"]
        text = sorted((c for c in left if holds[t][c] == "text"), key=lambda c: d[c].nunique())
        if t in ("invoices", "readings"):
            take("amount" if t == "invoices" else "value", numbers)
        if t in ("events", "readings"):
            take("kind" if t == "events" else "sensor", text)
        if t == "entity":
            out |= {f"entity.attributes.{c}": "number" for c in numbers}
            out |= {f"entity.attributes.{c}": "category" for c in text if d[c].nunique() <= MOST_LEVELS}
    out |= _suggest_dates(files, out)
    return out


def _suggest_dates(files: dict[str, pd.DataFrame], chosen: dict[str, str]) -> dict[str, str]:
    """The whole span of the records, with the last 30 percent kept for testing."""
    if "entity.start" not in chosen or "outcome.time" not in chosen:
        return {}
    first = _dates(files["entity"][chosen["entity.start"]]).min() + pd.Timedelta(days=90)
    seen = [
        _dates(files[t][chosen[f"{t}.{c}"]]).max()
        for t, c in (("outcome", "time"), ("events", "time"), ("invoices", "paid"), ("readings", "time"))
        if f"{t}.{c}" in chosen
    ]
    last = max(seen) - pd.Timedelta(days=30)
    if last <= first:
        return {}
    return {"snapshots.first": str(first.date()), "snapshots.last": str(last.date()), "split.test_from": str((first + 0.7 * (last - first)).date())}


def study_from(form: dict[str, str]) -> dict:
    """The study file's contents from the filled-in form. Every value is checked by the same reader as a hand-written one."""
    raw: dict = {"entity": {"attributes": {}}, "outcome": {"repeats": form.get("outcome.repeats") == "yes"}, "snapshots": {}, "split": {}}
    if form.get("name"):
        raw["name"] = form["name"]
    for field, value in form.items():
        part, _, rest = field.partition(".")
        if not rest or value == "" or field == "outcome.repeats" or (part in TABLES and not form.get(f"{part}.file")):
            continue
        if rest.startswith("attributes."):
            raw["entity"]["attributes"][rest[len("attributes.") :]] = value
        else:
            raw.setdefault(part, {})[rest] = int(value) if rest in DAYS and value.isascii() and value.isdigit() else value
    return raw


def _select(field: str, label: str, options: list[str], chosen: str, blank: str = "choose") -> str:
    opts = "".join(f"<option value='{escape(o)}'{' selected' if o == chosen else ''}>{escape(o)}</option>" for o in options)
    return f"<p><label>{escape(label)}<br><select name='{escape(field)}'><option value=''>{escape(blank)}</option>{opts}</select></label></p>"


def _input(field: str, label: str, value: str, kind: str = "text") -> str:
    return f"<p><label>{escape(label)}<br><input type='{kind}' name='{escape(field)}' value='{escape(value)}'></label></p>"


def _page(folder: Path, body: str) -> str:
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>Set up a study</title><style>{CSS}select,input,button{{font:inherit;max-width:100%;padding:6px}}fieldset{{border:1px solid var(--line);border-radius:10px;margin:12px 0;min-width:0}}"
        f"pre{{white-space:pre-wrap}}</style></head><body><main><h1>Set up a study</h1><p class='muted'>Files in {escape(str(folder))}. Everything stays on this computer.</p>{body}</main></body></html>"
    )


def files_page(folder: Path, key: str, form: dict[str, str], message: str = "") -> str:
    names = csv_files(folder)
    if not names:
        return _page(folder, "<p role='alert'>There are no CSV files in this folder. Export your records as CSV files into it, then reload.</p>")
    picks = "".join(
        _select(f"{t}.file", what + ("" if need else " (if you have them)"), names, form.get(f"{t}.file", ""), "choose" if need else "none")
        for t, (what, need, _) in TABLES.items()
    )
    return _page(
        folder,
        f"{message}<h2>1. Which file holds what</h2><form method='post' action='/columns'><input type='hidden' name='key' value='{key}'>{picks}<button>Next: columns</button></form>",
    )


def columns_page(folder: Path, key: str, form: dict[str, str], message: str = "") -> str:
    h = [
        f"{message}<h2>2. Columns and dates</h2><p>Filled in from what the columns hold. Check each one.</p><form method='post' action='/check'><input type='hidden' name='key' value='{key}'>"
    ]
    for t, (what, _, fields) in TABLES.items():
        name = form.get(f"{t}.file", "")
        if not name:
            continue
        cols = list(_table(folder, name).columns)
        h.append(f"<fieldset><legend>{escape(what)}: {escape(name)}</legend><input type='hidden' name='{t}.file' value='{escape(name)}'>")
        h += [_select(f"{t}.{f}", label, cols, form.get(f"{t}.{f}", "")) for f, label in fields.items()]
        if t == "entity":
            used = {form.get("entity.id"), form.get("entity.start")}
            h += [
                _select(f"entity.attributes.{c}", f"Use {c} as", ["number", "category"], form.get(f"entity.attributes.{c}", ""), "leave out")
                for c in cols
                if c not in used
            ]
        if t == "outcome":
            h.append(_input("outcome.label", "The outcome in words, for example: cancels in the next 30 days", form.get("outcome.label", "")))
            tick = " checked" if form.get("outcome.repeats") == "yes" else ""
            h.append(f"<p><label><input type='checkbox' name='outcome.repeats' value='yes'{tick}> It can happen more than once to the same one</label></p>")
        h.append("</fieldset>")
    h.append("<fieldset><legend>Dates</legend>")
    h += [_input(f"snapshots.{f}", label, form.get(f"snapshots.{f}", default), "number") for f, (label, default) in DAYS.items()]
    h += [_input(f, label, form.get(f, ""), "date") for f, label in DATES.items()]
    h.append("</fieldset>" + _input("name", "A title for the report", form.get("name", "")))
    h.append(
        "<button>Check how the records are cut</button> <button formaction='/save'>Save the study file</button>"
        "<p><label><input type='checkbox' name='replace' value='yes'> Replace study.json if there is one already</label></p></form>"
        f"<p><a href='/?key={key}'>Start again with other files</a></p>"
    )
    return _page(folder, "".join(h))


def _alert(text: str) -> str:
    return f"<p role='alert' class='note bad'>{escape(text)}</p>"


def respond(folder: Path, key: str, path: str, form: dict[str, str]) -> str:
    """One page for one request."""
    if path == "/":
        return files_page(folder, key, form)
    try:
        missing = [what for t, (what, need, _) in TABLES.items() if need and not form.get(f"{t}.file")]
        if missing:
            return files_page(folder, key, form, _alert(f"Choose a file for: {'; '.join(missing)}"))
        if path == "/columns":
            files = {t: _table(folder, form[f"{t}.file"]) for t in TABLES if form.get(f"{t}.file")}
            return columns_page(folder, key, form | suggest(files))
    except StudyError as e:
        return files_page(folder, key, form, _alert(str(e)))
    target = folder / "study.json"
    try:
        raw = study_from(form)
        if path == "/check":
            lines = describe_cut(parse_study(raw, folder))
            return columns_page(folder, key, form, f"<div class='card' role='status'><b>This works.</b><pre>{escape(chr(10).join(lines))}</pre></div>")
        describe_cut(parse_study(raw, folder))
        if target.exists() and form.get("replace") != "yes":
            raise StudyError("study.json is already in this folder. Tick the box beside the button to replace it")
        target.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        return columns_page(
            folder, key, form, f"<div class='card' role='status'><b>Saved.</b><p>Now run:</p><pre>correlate run \"{escape(str(target))}\"</pre></div>"
        )
    except StudyError as e:
        return columns_page(folder, key, form, _alert(str(e)))


def server(folder: Path, port: int) -> tuple[HTTPServer, str]:
    """Answers only this computer, only under its own address, and only with the key in the printed link."""
    key = secrets.token_urlsafe(16)

    class Handler(BaseHTTPRequestHandler):
        def _answer(self, query: str) -> None:
            form = {k: v[0] for k, v in parse_qs(query, keep_blank_values=True).items()}
            own = {f"{h}:{self.server.server_address[1]}" for h in ("127.0.0.1", "localhost")}
            path = urlsplit(self.path).path
            if self.headers.get("Host") not in own or not secrets.compare_digest(form.pop("key", "").encode(), key.encode()):
                return self._send(403, "Open the link that Correlate printed.")
            if path not in (("/",) if self.command == "GET" else ("/columns", "/check", "/save")):
                return self._send(404, "No such page.")
            self._send(200, respond(folder, key, path, form))

        def _send(self, code: int, text: str) -> None:
            body = text.encode()
            self.send_response(code)
            for k, v in {
                "Content-Type": "text/html; charset=utf-8",
                "Content-Length": str(len(body)),
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'",
            }.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            self._answer(urlsplit(self.path).query)

        def do_POST(self) -> None:
            self._answer(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode())

        def log_message(self, *_args) -> None:
            """Requests are not logged: they hold the key."""

    http = HTTPServer(("127.0.0.1", port), Handler)
    return http, f"http://127.0.0.1:{http.server_address[1]}/?key={key}"
