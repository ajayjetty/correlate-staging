"""Trend inside the lookback window, and the calendar month as an adjustment. Library functions; not in the report."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import StudyError
from .history import View
from .stats import Z95, logit


def trends(view: View, lookback: pd.Timedelta, kinds: list[str]) -> pd.DataFrame:
    """log((events in the recent half + 1) / (events in the earlier half + 1)): above 0 is rising."""
    out = pd.DataFrame(0.0, index=view.entities.index, columns=[f"{k}_trend" for k in kinds])
    if view.events is None:
        return out
    ev = view.events[view.events["time"] >= view.at - lookback]
    recent = ev["time"] >= view.at - lookback / 2
    for k in kinds:
        a, b = (ev[(ev["kind"] == k) & half].groupby("id").size().reindex(out.index).fillna(0) for half in (recent, ~recent))
        out[f"{k}_trend"] = np.log((a + 1) / (b + 1))
    return out


def link(rows: pd.DataFrame, name: str, month: bool = False) -> dict[str, float]:
    """One feature's link with the outcome, with calendar months held fixed when `month` is set."""
    x = rows[[name]].astype(float)
    if month:
        m = pd.get_dummies(pd.to_datetime(rows["at"]).dt.month, prefix="month", drop_first=True, dtype=float)
        if m.shape[1] == 0:
            raise StudyError("month adjustment: every row is in the same month")
        x = pd.concat([x, m], axis=1)
    f = logit(rows["label"].to_numpy(), x, rows["entity"].to_numpy())
    b, s = float(f.coef[name]), float(f.se[name])
    return {"log_odds": b, "low": b - Z95 * s, "high": b + Z95 * s}
