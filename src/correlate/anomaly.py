"""Flag days that look wrong in a daily series, judged only against the same weekday in the weeks before."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import StudyError

WEEKS, LIMIT, SCALE = 8, 5.0, 1.4826


def flag(series: pd.Series, weeks: int = WEEKS, limit: float = LIMIT) -> pd.DataFrame:
    """`series`: one value per calendar day, indexed by date, no gaps. Returns one row per judged day."""
    if not isinstance(series.index, pd.DatetimeIndex):
        raise StudyError("anomalies: the series must be indexed by date")
    s = series.sort_index()
    if s.index.has_duplicates or (s.index.to_series().diff().dropna() != pd.Timedelta(days=1)).any():
        raise StudyError("anomalies: one value per day is needed, with no missing or repeated days")
    if s.isna().any():
        raise StudyError("anomalies: the series has blank values")
    if len(s) <= 7 * weeks:
        raise StudyError(f"anomalies: needs more than {7 * weeks} days; the first {weeks} weeks are only used as history")
    v = s.to_numpy(float)
    past = np.stack([v[7 * (weeks - k) : len(v) - 7 * k] for k in range(1, weeks + 1)], axis=1)
    now = v[7 * weeks :]
    base = np.median(past, axis=1)
    # The spread comes from every day of the last `weeks` weeks, each against its own weekday's median, so 7 x `weeks`
    # values rather than `weeks`. A spread from 8 values alone is so noisy that a clean series is flagged far too often.
    # Deviations are pooled as proportions of each day's usual value, because busy weekdays vary more in amount.
    if (base <= 0).any():
        raise StudyError("anomalies: needs values above zero (amounts or counts), because spread is measured in proportions")
    dev = np.abs(past / base[:, None] - 1)
    rel = np.array([SCALE * np.median(dev[max(0, i - 6) : i + 1]) for i in range(len(now))])
    spread = rel * base
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(spread > 0, (now - base) / spread, np.where(now == base, 0.0, np.inf * np.sign(now - base)))
    return pd.DataFrame({"value": now, "usual": base, "spread": spread, "score": z, "flagged": np.abs(z) > limit}, index=s.index[7 * weeks :])
