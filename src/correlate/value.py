"""Customer value: who keeps buying, how much, and who is worth the most.

Repeat buying: BG/NBD (Fader, Hardie and Lee 2005). Spend per purchase: gamma-gamma (Fader and Hardie). Both are
assumptions about how customers behave; the fit cannot check them, and a business where customers leave on a date
(a cancelled subscription) needs the main Correlate study instead.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import optimize, special

from .config import StudyError
from .stats import Z95


def summarise(purchases: pd.DataFrame, end: pd.Timestamp, unit_days: float = 7.0) -> pd.DataFrame:
    """purchases: id, time, amount. Only purchases before `end` are used. Per customer: x (repeat purchases),
    t_x (time of last purchase), T (time watched), m (mean repeat spend), measured from the first purchase."""
    p = purchases[purchases["time"] < end]
    if p.empty:
        raise StudyError("customer value: no purchases before the end of the fitting period")
    g = p.sort_values("time").groupby("id")
    first, last, n = g["time"].min(), g["time"].max(), g.size()
    rep = p.merge(first.rename("first"), left_on="id", right_index=True)
    rep = rep[rep["time"] > rep["first"]].groupby("id")["amount"].mean()
    days = pd.Timedelta(days=unit_days)
    return pd.DataFrame({"x": (n - 1).astype(float), "t_x": (last - first) / days, "T": (end - first) / days, "m": rep.reindex(first.index).fillna(0.0)})


def season_clock(purchases: pd.DataFrame, end: pd.Timestamp, weeks: float) -> pd.Series:
    """Time that runs faster in busy months, in weeks, one value per day. A month's speed is its purchases per day in the
    last 52 weeks against the average. Right only for a business that was already running when the records begin: in a
    new one, early growth or early losses would be taken for a season."""
    year = end - pd.Timedelta(weeks=52)
    if purchases["time"].min() > year + pd.Timedelta(days=7):
        raise StudyError("customer value: adjusting for the season needs a full year of purchases before the end date")
    p = purchases[(purchases["time"] >= year) & (purchases["time"] < end)]
    per_day = p.groupby(p["time"].dt.month).size() / pd.Series(pd.date_range(year, end - pd.Timedelta(days=1)).month).value_counts()
    if per_day.isna().any():
        raise StudyError("customer value: a month of the last year has no purchases, so the season cannot be measured")
    days = pd.date_range(purchases["time"].min().normalize(), end + pd.Timedelta(days=round(7 * weeks)))
    speed = pd.Series(per_day.reindex(days.month).to_numpy() / (len(p) / 364), index=days)
    return (speed.cumsum() - speed) / 7


def _ll(params, x, tx, T):
    r, alpha, a, b = np.exp(params)
    one = special.betaln(a, b + x) - special.betaln(a, b) + special.gammaln(r + x) - special.gammaln(r) + r * np.log(alpha) - (r + x) * np.log(alpha + T)
    two = np.where(
        x > 0,
        special.betaln(a + 1, b + np.maximum(x, 1) - 1)
        - special.betaln(a, b)
        + special.gammaln(r + x)
        - special.gammaln(r)
        + r * np.log(alpha)
        - (r + x) * np.log(alpha + tx),
        -np.inf,
    )
    return -np.logaddexp(one, two).sum()


def fit_buying(c: pd.DataFrame) -> dict:
    x, tx, T = (c[k].to_numpy(float) for k in ("x", "t_x", "T"))
    if (x > 0).sum() < 30:
        raise StudyError("customer value: fewer than 30 customers bought twice; repeat buying cannot be estimated")
    res = optimize.minimize(_ll, np.log([0.5, 5.0, 1.0, 2.0]), args=(x, tx, T), method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-8, "fatol": 1e-8})
    res = optimize.minimize(_ll, res.x, args=(x, tx, T), method="BFGS")
    if not res.success and not np.isfinite(res.fun):
        raise StudyError("customer value: the repeat-buying model did not settle")
    cov = _hessian_cov(lambda v: _ll(v, x, tx, T), res.x)
    est = np.exp(res.x)
    se = np.sqrt(np.clip(np.diag(cov), 0, None))
    names = ("r", "alpha", "a", "b")
    fit = {n: {"value": float(e), "low": float(np.exp(v - Z95 * s)), "high": float(np.exp(v + Z95 * s))} for n, e, v, s in zip(names, est, res.x, se)}
    return fit | {"log_cov": cov}


def _hessian_cov(f, v, h=1e-4):
    k = len(v)
    H = np.zeros((k, k))
    for i in range(k):
        for j in range(k):
            e_i, e_j = np.eye(k)[i] * h, np.eye(k)[j] * h
            H[i, j] = (f(v + e_i + e_j) - f(v + e_i - e_j) - f(v - e_i + e_j) + f(v - e_i - e_j)) / (4 * h * h)
    return np.linalg.inv(H)


def alive(c: pd.DataFrame, p: dict) -> np.ndarray:
    r, alpha, a, b = (p[k]["value"] for k in ("r", "alpha", "a", "b"))
    x, tx, T = (c[k].to_numpy(float) for k in ("x", "t_x", "T"))
    ratio = np.where(x > 0, a / (b + np.maximum(x, 1) - 1) * ((alpha + T) / (alpha + tx)) ** (r + x), 0.0)
    return 1 / (1 + ratio)


def expected_purchases(c: pd.DataFrame, p: dict, t: float) -> np.ndarray:
    r, alpha, a, b = (p[k]["value"] for k in ("r", "alpha", "a", "b"))
    x, tx, T = (c[k].to_numpy(float) for k in ("x", "t_x", "T"))
    hyp = special.hyp2f1(r + x, b + x, a + b + x - 1, t / (alpha + T + t))
    top = (a + b + x - 1) / (a - 1) * (1 - ((alpha + T) / (alpha + T + t)) ** (r + x) * hyp)
    bottom = 1 + np.where(x > 0, a / (b + np.maximum(x, 1) - 1) * ((alpha + T) / (alpha + tx)) ** (r + x), 0.0)
    return top / bottom


def fit_spend(c: pd.DataFrame) -> dict:
    rep = c[c["x"] > 0]
    x, m = rep["x"].to_numpy(float), rep["m"].to_numpy(float)
    if (m <= 0).any():
        raise StudyError("customer value: repeat spend must be above zero")

    def nll(v):
        p, q, g = np.exp(v)
        return -(
            special.gammaln(p * x + q)
            - special.gammaln(p * x)
            - special.gammaln(q)
            + q * np.log(g)
            + (p * x - 1) * np.log(m)
            + p * x * np.log(x)
            - (p * x + q) * np.log(x * m + g)
        ).sum()

    res = optimize.minimize(nll, np.log([1.0, 2.0, 10.0]), method="Nelder-Mead", options={"maxiter": 4000})
    p, q, g = np.exp(res.x)
    return {"p": float(p), "q": float(q), "gamma": float(g), "log_cov": _hessian_cov(nll, res.x)}


def expected_spend(c: pd.DataFrame, s: dict) -> np.ndarray:
    p, q, g = s["p"], s["q"], s["gamma"]
    x, m = c["x"].to_numpy(float), c["m"].to_numpy(float)
    if q <= 1:
        raise StudyError("customer value: spend per purchase is too spread out to have an average")
    pop = p * g / (q - 1)
    return np.where(x > 0, (g + m * x) * p / (p * x + q - 1), pop)


def totals(c: pd.DataFrame, buying: dict, spend: dict, t: float, draws: int = 1000, seed: int = 7) -> dict:
    """95% range for the total purchases and total spend over the next t: each draw takes fitted figures that the data
    allow, then lets every customer behave by chance under them (stop or stay, buy, spend)."""
    rng = np.random.default_rng(seed)
    x, m = c["x"].to_numpy(float), c["m"].to_numpy(float)
    T = c["T"].to_numpy(float)
    # numpy on macOS warns in this product although the result is finite; what matters is checked below.
    with np.errstate(all="ignore"):
        n_buy = rng.multivariate_normal(np.log([buying[k]["value"] for k in ("r", "alpha", "a", "b")]), buying["log_cov"], draws)
        n_spend = rng.multivariate_normal(np.log([spend[k] for k in ("p", "q", "gamma")]), spend["log_cov"], draws)
    if not (np.isfinite(n_buy).all() and np.isfinite(n_spend).all()):
        raise StudyError("customer value: the fitted figures are too uncertain to give a range for the totals")
    purchases, money = np.empty(draws), np.empty(draws)
    for i in range(draws):
        r, alpha, a, b = np.exp(n_buy[i])
        p, q, g = np.exp(n_spend[i])
        still = rng.random(len(c)) < alive(c, {k: {"value": v} for k, v in zip(("r", "alpha", "a", "b"), (r, alpha, a, b))})
        rate = rng.gamma(r + x, 1 / (alpha + T))
        stop = np.clip(rng.beta(a, b + x), 1e-12, 1)
        bought = np.where(still, np.minimum(rng.poisson(rate * t), rng.geometric(stop)), 0)
        nu = rng.gamma(p * x + q, 1 / (g + m * x))
        purchases[i] = bought.sum()
        money[i] = rng.gamma(np.maximum(p * bought, 1e-12), 1 / nu)[bought > 0].sum()
    return {k: {"low": float(np.quantile(v, 0.025)), "high": float(np.quantile(v, 0.975))} for k, v in (("purchases", purchases), ("spend", money))}


def value(purchases: pd.DataFrame, end: pd.Timestamp, weeks: float = 26.0, season: bool = False) -> tuple[pd.DataFrame, dict]:
    c = summarise(purchases, end)
    ahead = weeks
    if season:
        clock = season_clock(purchases, end, weeks)
        g = purchases[purchases["time"] < end].groupby("id")["time"]
        first, last = (clock[t.reindex(c.index).dt.normalize()].to_numpy() for t in (g.min(), g.max()))
        c["t_x"], c["T"], ahead = last - first, clock[end] - first, float(clock.iloc[-1] - clock[end])
    p = fit_buying(c)
    s = fit_spend(c)
    c["still_active"] = alive(c, p)
    c["purchases_next"] = expected_purchases(c, p, ahead)
    c["value_next"] = c["purchases_next"] * expected_spend(c, s)
    q = c["value_next"].rank(pct=True, method="first")
    c["segment"] = np.select([c["still_active"] < 0.2, q > 0.9, q > 0.5], ["probably gone", "top 10%", "middle 40%"], "lower 50%")
    return c, {"buying": p, "spend": s, "weeks_ahead": weeks, "totals": totals(c, p, s, ahead)}
