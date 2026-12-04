"""Does what we say about the past change once the future is known?

The engine cuts every table by date, but it cannot see how those tables were made. If someone listed only customers
who bought again later, or dated an outcome by what came after it, the files already hold the future. One export
cannot show that. Two can: the same preparation run on records up to an early day, and on all records. At every
moment whose outcome window closed by the early day, both must count the same entities, with the same labels and
the same features. A difference proves the preparation used later records (or that old records were corrected).
No difference does not prove it clean: it covers only these two days.
"""

from __future__ import annotations

import pandas as pd

from .config import Study, StudyError
from .features import built_in, category_levels
from .history import read_tables
from .panel import counted_view, snapshot_moments


def compare_cut(early: Study, full: Study, cut: pd.Timestamp) -> list[dict]:
    if early.snapshots != full.snapshots or early.outcome.repeats != full.outcome.repeats or early.entity.attributes != full.entity.attributes:
        raise StudyError("compare-cut: both studies must have the same snapshots, outcome.repeats and entity.attributes")
    if early.packs or full.packs:
        raise StudyError("compare-cut: packs are not compared; remove them from both studies first")
    a, b = read_tables(early), read_tables(full)
    for what, dates in (("events", a.events["time"] if a.events is not None else None), ("outcomes", a.outcomes["time"])):
        if dates is not None and (dates >= cut).any():
            raise StudyError(f"compare-cut: the early export holds {what} on or after {cut.date()}, so it is not cut there")
    if (a.events is None) != (b.events is None) or (a.invoices is None) != (b.invoices is None):
        raise StudyError("compare-cut: both studies must have the same tables")
    horizon, lookback = pd.Timedelta(days=full.snapshots.horizon_days), pd.Timedelta(days=full.snapshots.lookback_days)
    levels = category_levels(b.entities, full.entity.attributes)
    kinds = sorted(set(a.events["kind"]) | set(b.events["kind"])) if b.events is not None else []
    out = []
    for t in snapshot_moments(full):
        if t + horizon > cut:
            break
        sides = []
        for study, tables in ((early, a), (full, b)):
            view = counted_view(study, tables, tables.outcomes.groupby("id")["time"].min(), t)
            feats, _ = built_in(
                view,
                lookback,
                study.entity.attributes,
                levels,
                b.entities,
                kinds,
                study.entity.tenure,
                sorted(b.readings["sensor"].unique()) if b.readings is not None else None,
            )
            hits = tables.outcomes[(tables.outcomes["time"] >= t) & (tables.outcomes["time"] < t + horizon)]["id"]
            sides.append((feats, pd.Series(view.entities.index.isin(hits), index=view.entities.index)))
        (fa, la), (fb, lb) = sides
        both = fa.index.intersection(fb.index)
        cols = sorted(set(fa.columns) | set(fb.columns))
        x, y = fa.reindex(index=both, columns=cols), fb.reindex(index=both, columns=cols)
        differs = ~((x == y) | (x.isna() & y.isna()))
        out.append(
            {
                "at": t,
                "early": len(fa),
                "full": len(fb),
                "only_early": len(fa.index.difference(fb.index)),
                "only_full": len(fb.index.difference(fa.index)),
                "labels_differ": int((la[both] != lb[both]).sum()),
                "features_differ": [c for c in cols if differs[c].any()],
            }
        )
    if not out:
        raise StudyError("compare-cut: no snapshot's outcome window closes by the cut date")
    return out


def clean(result: list[dict]) -> bool:
    return not any(r["only_early"] or r["only_full"] or r["labels_differ"] or r["features_differ"] for r in result)
