"""Features: numbers about each entity, computed from a `View` (only what was known before the snapshot).

A feature builder takes a view and the lookback length and returns one row per entity in `view.entities`.
The built-in builders are below. Packs add more through the same shape (see `packs.py`).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pandas as pd

from .history import View


@dataclass(frozen=True)
class FeatureBuilder:
    name: str
    describe: str
    build: Callable[[View, pd.Timedelta], pd.DataFrame]


@dataclass(frozen=True)
class FeatureInfo:
    name: str
    meaning: str
    source: str  # "built-in" or the pack's name


def _attributes(view: View, attributes: dict[str, str], tenure: bool) -> tuple[pd.DataFrame, list[FeatureInfo]]:
    ents = view.entities
    out = pd.DataFrame(index=ents.index)
    info = []
    if tenure:
        out["tenure_days"] = (view.at - ents["start"]).dt.days.astype(float)
        info.append(FeatureInfo("tenure_days", "days since the entity started", "built-in"))
    for col, kind in attributes.items():
        if kind == "number":
            out[col] = ents[col].astype(float)
            info.append(FeatureInfo(col, f"the entity's {col}", "built-in"))
    return out, info


def category_levels(entities: pd.DataFrame, attributes: dict[str, str]) -> dict[str, list[str]]:
    """Levels of each category, fixed once for the whole study so every snapshot has the same columns.
    The most common level is the reference and gets no column."""
    levels = {}
    for col, kind in attributes.items():
        if kind == "category":
            counts = entities[col].value_counts()
            levels[col] = sorted(counts.index[1:]) if len(counts) > 1 else []
    return levels


def category_columns(view: View, levels: dict[str, list[str]], entities: pd.DataFrame) -> tuple[pd.DataFrame, list[FeatureInfo]]:
    out = pd.DataFrame(index=view.entities.index)
    info = []
    for col, lv in levels.items():
        ref = entities[col].value_counts().index[0]
        for level in lv:
            name = f"{col}={level}"
            out[name] = (view.entities[col] == level).astype(float)
            info.append(FeatureInfo(name, f"{col} is {level} (compared with {ref})", "built-in"))
    return out, info


def event_counts(view: View, lookback: pd.Timedelta, kinds: list[str]) -> pd.DataFrame:
    out = pd.DataFrame(0.0, index=view.entities.index, columns=[f"{k}_count" for k in kinds])
    if view.events is None or not kinds:
        return out
    recent = view.events[view.events["time"] >= view.at - lookback]
    counts = recent.groupby(["id", "kind"]).size().unstack(fill_value=0)
    for k in kinds:
        if k in counts.columns:
            out[f"{k}_count"] = counts[k].reindex(out.index).fillna(0).astype(float)
    return out


def days_since_last_event(view: View, cap_days: float) -> pd.Series:
    if view.events is None:
        return pd.Series(cap_days, index=view.entities.index)
    last = view.events.groupby("id")["time"].max().reindex(view.entities.index)
    return ((view.at - last).dt.days.astype(float)).fillna(cap_days).clip(upper=cap_days)


def invoice_features(view: View, lookback: pd.Timedelta) -> pd.DataFrame:
    out = pd.DataFrame(0.0, index=view.entities.index, columns=["late_invoices", "invoiced_amount"])
    if view.invoices is None:
        return out
    inv = view.invoices[view.invoices["due"] >= view.at - lookback]
    # Late is knowable at the due date: not paid by then. `paid` after `view.at` is already blanked by the view.
    # Compared by calendar day: paid on the due day is on time, whatever the time of day.
    late = inv["paid"].isna() | (inv["paid"].dt.normalize() > inv["due"].dt.normalize())
    out["late_invoices"] = late.groupby(inv["id"]).sum().reindex(out.index).fillna(0).astype(float)
    out["invoiced_amount"] = inv.groupby("id")["amount"].sum().reindex(out.index).fillna(0).astype(float)
    return out


def reading_features(view: View, lookback: pd.Timedelta, sensors: list[str]) -> pd.DataFrame:
    """Per sensor: mean over the window, and later-half mean minus earlier-half mean. A machine with no reading in a
    half is left blank, and blank features stop the run: missing readings are not filled in."""
    out = pd.DataFrame(index=view.entities.index)
    r = view.readings[view.readings["time"] >= view.at - lookback] if view.readings is not None else None
    for s in sensors:
        x = r[r["sensor"] == s] if r is not None else pd.DataFrame(columns=["id", "time", "value"])
        late = x["time"] >= view.at - lookback / 2
        out[f"{s}_mean"] = x.groupby("id")["value"].mean().reindex(out.index)
        out[f"{s}_change"] = (x[late].groupby("id")["value"].mean() - x[~late].groupby("id")["value"].mean()).reindex(out.index)
    return out


def built_in(
    view: View,
    lookback: pd.Timedelta,
    attributes: dict[str, str],
    levels: dict[str, list[str]],
    entities_all: pd.DataFrame,
    kinds: list[str],
    tenure: bool = True,
    sensors: list[str] | None = None,
) -> tuple[pd.DataFrame, list[FeatureInfo]]:
    parts, info = [], []
    a, ai = _attributes(view, attributes, tenure)
    parts.append(a)
    info += ai
    c, ci = category_columns(view, levels, entities_all)
    parts.append(c)
    info += ci
    days = lookback.days
    if kinds:
        parts.append(event_counts(view, lookback, kinds))
        info += [FeatureInfo(f"{k}_count", f"number of '{k}' events in the {days} days before the snapshot", "built-in") for k in kinds]
        parts.append(days_since_last_event(view, float(days)).rename("days_since_last_event").to_frame())
        info.append(FeatureInfo("days_since_last_event", f"days since any event, capped at {days}", "built-in"))
    if sensors:
        parts.append(reading_features(view, lookback, sensors))
        for s in sensors:
            info += [
                FeatureInfo(f"{s}_mean", f"average '{s}' reading in the {days} days before the snapshot", "built-in"),
                FeatureInfo(f"{s}_change", f"average '{s}' in the later half of those {days} days minus the earlier half", "built-in"),
            ]
    if view.invoices is not None:
        parts.append(invoice_features(view, lookback))
        info += [
            FeatureInfo("late_invoices", f"invoices due in the {days} days before the snapshot and not paid by their due date", "built-in"),
            FeatureInfo("invoiced_amount", f"total of invoices due in the {days} days before the snapshot", "built-in"),
        ]
    frame = pd.concat(parts, axis=1)
    return frame, info
