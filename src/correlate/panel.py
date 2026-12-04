"""Snapshots: one row per entity per snapshot moment, with features from before it and the outcome after it.

At each snapshot moment `t`:
- an entity is counted if it had started at least `lookback_days` before `t` (so every feature is measured over
  the same length of history) and, for an outcome that happens once (leaving), had not
  had it yet;
- its features come from `view_before(t)`;
- its label is 1 when the outcome happens in [t, t + horizon).

Time split, with no leakage across it:
- training rows are snapshots whose whole label window ends on or before `test_from`;
- test rows are snapshots at or after `test_from`;
- snapshots in between are dropped, because their labels would look into the test period.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import Study, StudyError
from .features import FeatureInfo, built_in, category_levels
from .history import Tables, View, view_before
from .packs import Pack, check_output


@dataclass(frozen=True)
class Panel:
    rows: pd.DataFrame  # columns: entity, at, label, part ("train" / "test"), then feature columns
    features: list[FeatureInfo]
    dropped_gap: int
    moments: list[pd.Timestamp]


def snapshot_moments(study: Study) -> list[pd.Timestamp]:
    s = study.snapshots
    out, t = [], pd.Timestamp(s.first)
    while t <= pd.Timestamp(s.last):
        out.append(t)
        t += pd.Timedelta(days=s.every_days)
    return out


def last_known_date(tables: Tables) -> pd.Timestamp:
    """The latest date at which something is recorded as having happened: an event, an outcome or a payment.
    Due dates and start dates are left out, because they can lie in the future (an open invoice due next month)."""
    dates = [tables.outcomes["time"].max()]
    if tables.events is not None:
        dates.append(tables.events["time"].max())
    if tables.invoices is not None:
        dates.append(tables.invoices["paid"].max())
    if tables.readings is not None:
        dates.append(tables.readings["time"].max())
    return max(d for d in dates if pd.notna(d))


def counted_view(study: Study, tables: Tables, first_outcome: pd.Series, t: pd.Timestamp) -> View:
    """The past at `t`, holding only the entities counted at `t`."""
    view = view_before(tables, t)
    ents = view.entities[view.entities["start"] <= t - pd.Timedelta(days=study.snapshots.lookback_days)]
    if not study.outcome.repeats:
        done = first_outcome.reindex(ents.index)
        ents = ents[~(done < t).to_numpy()]
    return View(view.at, ents, view.events, view.invoices, view.readings)


def build_panel(study: Study, tables: Tables, packs: list[Pack]) -> Panel:
    horizon = pd.Timedelta(days=study.snapshots.horizon_days)
    lookback = pd.Timedelta(days=study.snapshots.lookback_days)
    moments = snapshot_moments(study)
    end = last_known_date(tables)
    if moments[-1] + horizon > end + pd.Timedelta(days=1):
        raise StudyError(
            f"the last snapshot ({moments[-1].date()}) plus the {horizon.days}-day horizon runs past the "
            f"last date in your data ({end.date()}). Move snapshots.last earlier, or the last labels would be "
            "counted as 'did not happen' when they are only unknown"
        )

    kinds = sorted(tables.events["kind"].unique()) if tables.events is not None else []
    sensors = sorted(tables.readings["sensor"].unique()) if tables.readings is not None else []
    levels = category_levels(tables.entities, study.entity.attributes)
    first_outcome = tables.outcomes.groupby("id")["time"].min()
    test_from = pd.Timestamp(study.test_from)

    frames, info = [], None
    dropped = 0
    for t in moments:
        if t + horizon > test_from and t < test_from:
            dropped += 1
            continue
        view = counted_view(study, tables, first_outcome, t)
        ids = view.entities.index
        if len(ids) == 0:
            continue
        feats, finfo = built_in(view, lookback, study.entity.attributes, levels, tables.entities, kinds, study.entity.tenure, sensors)
        for pack in packs:
            for b in pack.builders:
                extra = check_output(pack, b, b.build(view, lookback), ids)
                clash = sorted(set(extra.columns) & set(feats.columns))
                if clash:
                    raise StudyError(f"pack '{pack.name}', builder '{b.name}': column(s) {', '.join(clash)} already made by another builder")
                feats = pd.concat([feats, extra], axis=1)
                if info is None:
                    finfo += [FeatureInfo(c, b.describe, pack.name) for c in extra.columns]
        info = info or finfo
        hits = tables.outcomes[(tables.outcomes["time"] >= t) & (tables.outcomes["time"] < t + horizon)]
        label = pd.Series(ids.isin(hits["id"]).astype(int), index=ids)
        part = "test" if t >= test_from else "train"
        frame = feats.copy()
        frame.insert(0, "part", part)
        frame.insert(0, "label", label)
        frame.insert(0, "at", t)
        frame.insert(0, "entity", ids)
        frames.append(frame.reset_index(drop=True))

    if not frames:
        raise StudyError("no snapshot has any entity in it. Check snapshots.first and the entity start dates")
    rows = pd.concat(frames, ignore_index=True)
    names = [f.name for f in info]
    if rows[names].isna().any().any():
        bad = [n for n in names if rows[n].isna().any()]
        raise StudyError(f"feature(s) with blank values: {', '.join(bad)}. Fill them in your data or leave the column out")
    for part in ("train", "test"):
        sub = rows[rows["part"] == part]
        if sub.empty:
            raise StudyError(f"the {part} period has no snapshots. Move split.test_from")
        if sub["label"].nunique() < 2:
            raise StudyError(f"in the {part} period the outcome either always or never happens; nothing can be learned")
    return Panel(rows, info, dropped, moments)


def usable_features(panel: Panel) -> list[FeatureInfo]:
    """Features that vary in the training period. A constant column cannot be estimated and is reported as such."""
    train = panel.rows[panel.rows["part"] == "train"]
    return [f for f in panel.features if np.nanstd(train[f.name].to_numpy()) > 0]
