"""More ways to estimate an effect, all under the caller's written assumptions. `by_group` is library only (its check failed); the rest are in the report.

Rows hold `entity`, `label` (0/1), the treatment and the confounders.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as sps

from .causal import flexible
from .config import StudyError
from .stats import Z95, bh, logit, predict


def _groups_sum(values: np.ndarray, entity: pd.Series) -> np.ndarray:
    return pd.Series(values).groupby(entity.to_numpy()).sum().to_numpy()


def doubly_robust(rows: pd.DataFrame, t: str, outcome_confounders: list[str], treatment_confounders: list[str]) -> dict[str, float]:
    """Change in the chance of the outcome. Right if either the outcome model or the treatment model is right."""
    tr, y = rows[t].to_numpy(float), rows["label"].to_numpy(float)
    if not set(np.unique(tr)) == {0.0, 1.0}:
        raise StudyError("doubly robust estimate: the treatment must be 0 or 1, with both present")
    w = flexible(rows, treatment_confounders)
    ps = predict(logit(tr, w, rows["entity"].to_numpy()).coef, w) if len(w.columns) else np.full(len(rows), tr.mean())
    if ((ps < 0.01) | (ps > 0.99)).mean() > 0.05:
        raise StudyError("doubly robust estimate: treated and untreated rows do not overlap enough to compare")
    ps = ps.clip(0.01, 0.99)
    x = flexible(rows, outcome_confounders)
    m = {}
    for arm in (0.0, 1.0):
        k = tr == arm
        m[arm] = predict(logit(y[k], x[k], rows["entity"].to_numpy()[k]).coef, x) if len(x.columns) else np.full(len(rows), y[k].mean())
    psi = m[1.0] - m[0.0] + tr * (y - m[1.0]) / ps - (1 - tr) * (y - m[0.0]) / (1 - ps)
    est = psi.mean()
    se = float(np.sqrt((_groups_sum(psi - est, rows["entity"]) ** 2).sum()) / len(rows))
    return {"risk_difference": float(est), "se": se, "low": float(est - Z95 * se), "high": float(est + Z95 * se)}


def by_level(rows: pd.DataFrame, t: str, confounders: list[str]) -> dict[float, dict[str, float]]:
    """Log-odds of each treatment level against the lowest one, adjusted."""
    levels = sorted(rows[t].unique())
    if not 2 <= len(levels) <= 10:
        raise StudyError(f"treatment levels: needs 2 to 10 levels, found {len(levels)}")
    names = {f"__level_{v}": v for v in levels[1:]}
    x = pd.concat([pd.DataFrame({n: (rows[t] == v).astype(float) for n, v in names.items()}), flexible(rows, confounders)], axis=1)
    f = logit(rows["label"].to_numpy(), x, rows["entity"].to_numpy())
    return {v: {"log_odds": float(f.coef[n]), "low": float(f.coef[n] - Z95 * f.se[n]), "high": float(f.coef[n] + Z95 * f.se[n])} for n, v in names.items()}


def by_group(rows: pd.DataFrame, t: str, group: str, confounders: list[str], q: float = 0.05) -> dict[str, dict]:
    """Each group's log-odds effect against the effect in all other rows. `differs` after Benjamini-Hochberg."""
    out, ps = {}, []
    for g in sorted(rows[group].unique()):
        fits = []
        for d in (rows[rows[group] == g], rows[rows[group] != g]):
            if d[t].nunique() < 2 or d["label"].nunique() < 2:
                raise StudyError(f"groups: in or outside group '{g}' the treatment or the outcome never varies")
            f = logit(d["label"].to_numpy(), pd.concat([d[[t]], flexible(d, confounders)], axis=1), d["entity"].to_numpy())
            fits.append((float(f.coef[t]), float(f.se[t])))
        (b, s), (b0, s0) = fits
        ps.append(2 * sps.norm.sf(abs(b - b0) / np.hypot(s, s0)))
        out[g] = {"log_odds": b, "se": s, "others": b0, "difference": b - b0}
    for g, adj in zip(out, bh(np.array(ps))):
        out[g].update(q=float(adj), differs=bool(adj < q))
    return out
