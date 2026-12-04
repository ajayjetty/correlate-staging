"""Did a test or a promotion work, and how much did it add? Estimates under stated designs, not proof of cause:
a randomised test is fair by design; a promotion comparison is fair only if the groups would have moved together."""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from .config import StudyError
from .stats import Z95


def ab(a: pd.Series, b: pd.Series) -> dict[str, float]:
    """Randomised test: mean of b minus mean of a (a rate if values are 0/1), Welch interval."""
    if len(a) < 2 or len(b) < 2:
        raise StudyError("test result: each group needs at least two units")
    d = float(b.mean() - a.mean())
    se = float(np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))
    return {"difference": d, "low": d - Z95 * se, "high": d + Z95 * se, "a_mean": float(a.mean()), "b_mean": float(b.mean()), "a_n": len(a), "b_n": len(b)}


def _did(rows: pd.DataFrame, start) -> tuple[float, float]:
    d = rows.copy()
    d["on"] = (d["treated"] == 1) & (d["period"] >= start)
    x = pd.concat(
        [
            d[["on"]].astype(float),
            pd.get_dummies(d["unit"], prefix="u", drop_first=True, dtype=float),
            pd.get_dummies(d["period"], prefix="p", drop_first=True, dtype=float),
        ],
        axis=1,
    )
    res = sm.OLS(d["y"].to_numpy(float), sm.add_constant(x)).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["unit"])[0]})
    return float(res.params["on"]), float(res.bse["on"])


def promotion(rows: pd.DataFrame, start, log: bool = True) -> dict:
    """rows: unit, period, treated (0/1, fixed per unit), y. Difference in differences from `start` on.
    With log=True the effect is on log(y) and reported as a percentage change."""
    need = {"unit", "period", "treated", "y"}
    if not need <= set(rows.columns):
        raise StudyError(f"promotion: needs columns {', '.join(sorted(need))}")
    if rows.groupby("unit")["treated"].nunique().max() > 1:
        raise StudyError("promotion: 'treated' must be the same in every period for a unit")
    if rows["treated"].nunique() < 2:
        raise StudyError("promotion: needs units with and without the promotion")
    pre = sorted(rows.loc[rows["period"] < start, "period"].unique())
    if len(pre) < 4:
        raise StudyError("promotion: needs at least 4 periods before the start, to check the groups moved together")
    if log and (rows["y"] <= 0).any():
        raise StudyError("promotion: values must be above zero for a percentage effect")
    d = rows.assign(y=np.log(rows["y"]) if log else rows["y"])
    b, s = _did(d, start)
    pb, ps = _did(d[d["period"] < start], pre[len(pre) // 2])
    conv = (lambda v: float(np.expm1(v))) if log else float
    return {
        "effect": conv(b),
        "low": conv(b - Z95 * s),
        "high": conv(b + Z95 * s),
        "scale": "percent change" if log else "difference",
        "pre_check": {"effect": conv(pb), "low": conv(pb - Z95 * ps), "high": conv(pb + Z95 * ps), "passed": bool(abs(pb) <= Z95 * ps)},
    }
