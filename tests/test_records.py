"""Planted problems in the records are listed, one by one, and clean records list nothing."""

from dataclasses import replace

import pandas as pd
import pytest

from correlate import example
from correlate.config import load_study
from correlate.history import read_tables
from correlate.records import problems


@pytest.fixture(scope="module")
def study(demo_study):
    return load_study(demo_study)


@pytest.fixture(scope="module")
def clean(study):
    return read_tables(study)


def test_clean_records_list_nothing(tmp_path):
    for seed in range(34001, 34006):
        s = load_study(example.make(tmp_path / str(seed), customers=800, seed=seed))
        assert problems(s, read_tables(s)) == []


def plant(t, what):
    ents, ev, inv, out = t.entities.copy(), t.events, t.invoices, t.outcomes
    stayed = ents.index.difference(out["id"])
    if what == "repeated invoices":
        return replace(t, invoices=pd.concat([inv, inv.head(5)])), 5, "invoices that repeat"
    if what == "repeated outcomes":
        return replace(t, outcomes=pd.concat([out, out.head(4)])), 4, "outcomes recorded more than once"
    if what == "ten empty days":
        first = pd.Timestamp("2024-05-01")
        return replace(t, events=ev[(ev["time"] < first) | (ev["time"] >= first + pd.Timedelta(days=10))]), 10, "from 2024-05-01 to 2024-05-10"
    if what == "placeholder start":
        ents.loc[ents.index[::3], "start"] = pd.Timestamp("2023-01-01")
        return replace(t, entities=ents), None, "all start on 2023-01-01"
    if what == "event before start":
        early = pd.DataFrame({"id": stayed[:3], "time": pd.Timestamp("2023-01-01"), "kind": "login"})
        ents.loc[stayed[:3], "start"] = pd.Timestamp("2023-01-02")
        ev = ev[~ev["id"].isin(stayed[:3])]
        return replace(t, entities=ents, events=pd.concat([ev, early])), 3, "before the entity started"
    if what == "event after leaving":
        late = pd.DataFrame({"id": out["id"].head(6), "time": out["time"].head(6) + pd.Timedelta(days=9), "kind": "login"})
        return replace(t, events=pd.concat([ev, late])), 6, "after the entity had the outcome"
    inv = inv.reset_index(drop=True)
    inv.loc[:1, "amount"] = [0, -5]
    return replace(t, invoices=inv), 2, "zero or less"


@pytest.mark.parametrize(
    "what",
    ["repeated invoices", "repeated outcomes", "ten empty days", "placeholder start", "event before start", "event after leaving", "invoices of zero or less"],
)
def test_each_planted_problem_is_listed_and_nothing_else(study, clean, what):
    tables, count, words = plant(clean, what)
    found = problems(study, tables)
    assert len(found) == 1 and words in found[0]["found"], found
    assert count is None or found[0]["count"] == count
