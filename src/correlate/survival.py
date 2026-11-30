"""Time to the outcome with features that change over time. Links only, never causes."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.duration.hazard_regression import PHReg

from .config import StudyError
from .stats import Z95


def hazard(rows: pd.DataFrame, names: list[str]) -> dict[str, dict[str, float]]:
    """Cox model. One row per entity per spell: columns start, stop, event (1 if the outcome came at stop), features.

    Spells of one entity do not overlap, so partial-likelihood errors are used as they are.
    """
    if not (rows["stop"] > rows["start"]).all():
        raise StudyError("hazard model: every spell must stop after it starts")
    if rows["event"].sum() == 0:
        raise StudyError("hazard model: the outcome never happens")
    ordered = rows.sort_values(["entity", "start"])
    if (ordered["start"] < ordered.groupby("entity")["stop"].shift()).any():
        raise StudyError("hazard model: spells of one entity overlap")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = PHReg(rows["stop"], rows[names], status=rows["event"], entry=rows["start"], ties="efron").fit()
    out = {}
    for n, b, s in zip(names, res.params, res.bse):
        if not np.isfinite([b, s]).all():
            raise StudyError(f"hazard model: '{n}' could not be estimated")
        out[n] = {"log_hazard": float(b), "low": float(b - Z95 * s), "high": float(b + Z95 * s)}
    return out


def survival_curve(duration: pd.Series, happened: pd.Series) -> pd.DataFrame:
    """Kaplan-Meier: share still without the outcome after each time. Entities still active (happened = 0) count until
    they were last seen. Columns: time, at_risk, share, low, high (95%, log-log, so it stays between 0 and 1).
    One row per entity: every entity must have been watched from its own start."""
    if len(duration) == 0 or not (duration > 0).all() or not happened.isin([0, 1]).all():
        raise StudyError("survival curve: needs durations above zero and 0/1 for whether the outcome happened")
    d = pd.DataFrame({"t": duration.to_numpy(float), "e": happened.to_numpy(int)})
    out, share, green = [], 1.0, 0.0
    for t in np.sort(d.loc[d["e"] == 1, "t"].unique()):
        n, k = int((d["t"] >= t).sum()), int(((d["t"] == t) & (d["e"] == 1)).sum())
        share *= 1 - k / n
        if share > 0:
            green += k / (n * (n - k))
            w = Z95 * np.sqrt(green) / abs(np.log(share))
            low, high = share ** np.exp(w), share ** np.exp(-w)
        else:
            low = high = np.nan
        out.append((t, n, share, low, high))
    return pd.DataFrame(out, columns=["time", "at_risk", "share", "low", "high"])
