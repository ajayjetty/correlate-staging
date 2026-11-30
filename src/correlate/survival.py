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
