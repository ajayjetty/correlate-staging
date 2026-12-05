"""Flag days that look wrong in a daily series, judged only against the same weekday in the weeks before.

Days are compared as ratios (on a log scale), so half the usual and twice the usual are equally far away, and a day
with nothing recorded is always flagged. A weekday that is usually zero (closed on Saturdays) is not judged. Empty
days are left out of the history, the usual is scaled to the level of the last 7 days with something recorded, and the
spread is measured around that same usual."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import StudyError

WEEKS, LIMIT, SCALE = 8, 5.0, 1.4826
RECENT, MIN_RECENT = 84, 14


def flag(series: pd.Series, weeks: int = WEEKS, limit: float = LIMIT, recent: int = RECENT, min_recent: int = MIN_RECENT) -> pd.DataFrame:
    """`series`: one value per calendar day, indexed by date, no gaps. Returns one row per judged day."""
    if not isinstance(series.index, pd.DatetimeIndex):
        raise StudyError("anomalies: the series must be indexed by date")
    s = series.sort_index()
    if s.index.has_duplicates or (s.index.to_series().diff().dropna() != pd.Timedelta(days=1)).any():
        raise StudyError("anomalies: one value per day is needed, with no missing or repeated days")
    if s.isna().any():
        raise StudyError("anomalies: the series has blank values")
    if (s < 0).any():
        raise StudyError("anomalies: needs amounts or counts of zero or more, because days are compared as ratios")
    if len(s) <= 7 * weeks:
        raise StudyError(f"anomalies: needs more than {7 * weeks} days; the first {weeks} weeks are only used as history")
    v = s.to_numpy(float)
    past = np.stack([v[7 * (weeks - k) : len(v) - 7 * k] for k in range(1, weeks + 1)], axis=1)
    now = v[7 * weeks :]
    open_day = np.median(past, axis=1) > 0
    if not open_day.any():
        raise StudyError("anomalies: every weekday is usually zero, so there is nothing to compare with")
    # An empty day on a weekday that is usually open (a closure) is left out of the history: out of the weekday's
    # median and out of the spread. Kept in, it counts as an endlessly large miss and widens the band for 8 weeks.
    history = np.where(past > 0, past, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        weekday = np.where(open_day, np.nanmedian(np.where(open_day[:, None], history, 1.0), axis=1), 0.0)
        # The usual follows the level: the weekday median times the median of value / weekday median on the last 7
        # judged days with something recorded, all before this day. Until 7 such days exist the factor is 1.
        ratio = np.where(open_day & (now > 0), now / weekday, np.nan)
        seen = np.flatnonzero(~np.isnan(ratio))
        level = np.ones(len(now))
        for i in range(len(now)):
            before = seen[seen < i][-7:]
            if len(before) == 7:
                level[i] = np.median(ratio[before])
        base = weekday * level
        # The spread is measured around the same level-adjusted usual: the median miss of the last `recent` judged days
        # with something recorded, all before this day. Until `min_recent` such days exist it comes from every day of
        # the last `weeks` weeks, each against its own weekday's median (7 x `weeks` values; 8 alone are too noisy).
        dev = np.where(open_day[:, None], np.abs(np.log(history / weekday[:, None])), np.nan)
        away = np.log(now / base)
        miss = np.abs(away)
        spread = np.full(len(now), np.nan)
        for i in np.flatnonzero(open_day):
            before = seen[seen < i][-recent:]
            if len(before) >= min_recent:
                spread[i] = SCALE * np.median(miss[before])
            else:
                spread[i] = SCALE * np.nanmedian(dev[max(0, i - 6) : i + 1])
        z = np.where(away == 0, 0.0, away / spread)
        out = pd.DataFrame(
            {
                "value": now,
                "usual": base,
                "low": base * np.exp(-limit * spread),
                "high": base * np.exp(limit * spread),
                "score": z,
                "flagged": np.abs(z) > limit,
            },
            index=s.index[7 * weeks :],
        )
    return out[open_day]
