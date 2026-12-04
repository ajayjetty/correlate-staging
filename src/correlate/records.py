"""Problems in the records, listed before any result. Nothing is changed, removed or filled in."""

from __future__ import annotations

import pandas as pd

from .config import Study
from .history import Tables

GAP_DAYS = 7  # an unbroken run of at least this many days with no event at all
SHARED_START = 0.2  # share of entities on one start date that suggests a placeholder


def problems(study: Study, tables: Tables) -> list[dict]:
    """Each: what was found, how many, and why it matters."""
    out: list[dict] = []

    def add(found: str, count: int, why: str) -> None:
        if count:
            out.append({"found": found, "count": int(count), "why": why})

    starts = tables.entities["start"]
    common = starts.dt.normalize().value_counts()
    if len(starts) >= 20 and common.iloc[0] > SHARED_START * len(starts):
        add(
            f"entities that all start on {common.index[0].date()}",
            common.iloc[0],
            "This may be a placeholder. If so, set entity.tenure to false, or tenure means nothing.",
        )
    add(
        "outcomes recorded more than once (same entity, same time)",
        tables.outcomes.duplicated().sum(),
        "They count once here, but the export may hold other repeats.",
    )
    if tables.invoices is not None:
        add("invoices that repeat another one exactly", tables.invoices.duplicated().sum(), "Late invoices and invoiced amounts are counted twice.")
        add("invoices of zero or less", (tables.invoices["amount"] <= 0).sum(), "They may be refunds or corrections, and count as invoices here.")
    if tables.events is not None and len(tables.events):
        ev = tables.events
        add("events dated before the entity started", (ev["time"] < ev["id"].map(starts)).sum(), "A start date or an event date may be wrong.")
        if not study.outcome.repeats:
            done = ev["id"].map(tables.outcomes.groupby("id")["time"].min())
            later = ev["time"].dt.normalize() > done.dt.normalize()
            add("events dated after the entity had the outcome", later.sum(), "The outcome date may be wrong, or the entity came back.")
        # Events dated by day cannot be told from true repeats (two logins in one day), so only timed ones are compared.
        timed = ev[ev["time"] != ev["time"].dt.normalize()]
        add("events that repeat another one exactly, to the second", timed.duplicated().sum(), "Event counts are too high.")
        days = pd.Series(sorted(ev["time"].dt.normalize().unique()))
        gap = days.diff().dt.days - 1
        for i in gap.index[gap >= GAP_DAYS]:
            first, last = days[i - 1] + pd.Timedelta(days=1), days[i] - pd.Timedelta(days=1)
            add(f"days with no event at all, from {first.date()} to {last.date()}", gap[i], "Records may be missing. Every entity looks quiet then.")
    return out
