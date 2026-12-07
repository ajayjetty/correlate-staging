"""The setup page: its suggestions make a working study, and it answers only its own page."""

import json
import re
import threading
from html import unescape
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pandas as pd
import pytest

from correlate import example
from correlate.config import load_study
from correlate.report import check_against_truth
from correlate.run import run
from correlate.setup import respond, server, suggest

FILES = {"entity.file": "customers.csv", "outcome.file": "cancellations.csv", "events.file": "events.csv", "invoices.file": "invoices.csv"}


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    f = tmp_path_factory.mktemp("setup")
    example.make(f)
    return f


def filled(html: str) -> dict[str, str]:
    """What a browser would send from the page as it stands."""
    out = {}
    for name, body in re.findall(r"<select name='([^']+)'>(.*?)</select>", html):
        out[unescape(name)] = unescape((re.findall(r"value='([^']*)' selected", body) or [""])[0])
    for tag in re.findall(r"<input ([^>]+)>", html):
        if "type='checkbox'" not in tag or "checked" in tag:
            name, value = (re.search(rf"{k}='([^']*)'", tag).group(1) for k in ("name", "value"))
            out[unescape(name)] = unescape(value)
    return out


def test_the_suggestions_make_a_study_that_finds_what_was_planted(folder, tmp_path):
    (folder / "own.json").write_text((folder / "study.json").read_text())
    form = filled(respond(folder, "k", "/columns", FILES)) | {"outcome.label": "cancels in the next 30 days"}
    assert "This works" in respond(folder, "k", "/check", form)
    assert "already in this folder" in respond(folder, "k", "/save", form)
    assert "Saved." in respond(folder, "k", "/save", form | {"replace": "yes"})
    # Cause questions need their assumptions in words, so they are added by hand.
    raw = json.loads((folder / "study.json").read_text()) | {"causes": json.loads((folder / "own.json").read_text())["causes"]}
    (folder / "study.json").write_text(json.dumps(raw))
    checks = check_against_truth(run(load_study(folder / "study.json")), json.loads((folder / "truth.json").read_text()))
    hard = [c for c in checks if c["kind"] != "covered"]
    assert len(hard) == 13 and all(c["passed"] for c in hard), [c for c in hard if not c["passed"]]


def test_suggestions_do_not_depend_on_names(folder):
    files = {k.split(".")[0]: pd.read_csv(folder / v, dtype=str, keep_default_na=False) for k, v in FILES.items()}
    new = {(t, c): f"{t[0]}{i}" for t, d in files.items() for i, c in enumerate(d.columns)}
    renamed = {t: d.rename(columns={c: new[t, c] for c in d.columns}) for t, d in files.items()}
    want = {}
    for field, value in suggest(files).items():
        t, _, rest = field.partition(".")
        if rest.startswith("attributes."):
            want[f"{t}.attributes.{new[t, rest[11:]]}"] = value
        else:
            want[field] = new.get((t, value), value)
    assert suggest(renamed) == want and len(want) > 12


def test_a_wrong_choice_is_named_and_the_form_is_kept(folder):
    form = filled(respond(folder, "k", "/columns", FILES)) | {"outcome.label": "my own words", "entity.start": "plan"}
    html = respond(folder, "k", "/check", form)
    assert "role='alert'" in html and "more than one use" in html and "my own words" in html
    assert "not a CSV file in this folder" in respond(folder, "k", "/columns", FILES | {"entity.file": "../secret.csv"})


def test_every_field_has_a_label_and_the_page_runs_no_code(folder):
    for html in (respond(folder, "k", "/", {}), respond(folder, "k", "/columns", FILES)):
        assert "<script" not in html
        for field in re.findall(r"<select|<input(?! type='hidden')", html):
            assert field
        assert html.count("<label>") == len(re.findall(r"<select|<input (?!type='hidden')", html))


def test_only_its_own_link_is_answered(folder):
    http, link = server(folder, 0)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    try:
        base, key = link.split("?key=")
        assert "Which file holds what" in urlopen(link).read().decode()
        data = urlencode({"key": key} | FILES).encode()
        assert "Columns and dates" in urlopen(base + "columns", data).read().decode()
        for bad in (
            Request(base),
            Request(base + "?key=wrong"),
            Request(link, headers={"Host": "evil.example"}),
            Request(base + "save", urlencode(FILES).encode()),
        ):
            with pytest.raises(HTTPError, match="403"):
                urlopen(bad)
    finally:
        http.shutdown()
        http.server_close()
