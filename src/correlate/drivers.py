"""Why did the number move? Split a change in revenue or cost between two periods into volume, mix, price and
new or lost segments, with an interval for each part so a change that could be chance is shown as such.

This is arithmetic on what was sold, not a claim about causes: "price" means the price per unit changed, not why.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .config import StudyError

PARTS = ("volume", "mix", "price", "new and lost")


def split(before: pd.DataFrame, after: pd.DataFrame) -> dict[str, float]:
    """`before`, `after`: one row per segment with `units` and `amount`. The parts add up to the change exactly."""
    q0, q1 = before["units"], after["units"]
    r0, r1 = before["amount"], after["amount"]
    shared = q0.index[(q0 > 0)].intersection(q1.index[q1 > 0])
    if len(shared) == 0:
        raise StudyError("why did it move: no segment has units in both periods, so nothing can be compared")
    new_lost = float(r1.drop(shared).sum() - r0.drop(shared).sum())
    q0s, q1s, r0s, r1s = q0[shared], q1[shared], r0[shared], r1[shared]
    p0, p1 = r0s / q0s, r1s / q1s
    total0, total1 = q0s.sum(), q1s.sum()
    s0, s1, p = q0s / total0, q1s / total1, (p0 + p1) / 2
    # Each part uses the average of the two periods. Weighting by one period only makes a price change appear from
    # nothing when big orders get a lower price, as they do in real sales.
    volume = float((total1 - total0) * ((s0 + s1) / 2 * p).sum())
    mix = float((total0 + total1) / 2 * ((s1 - s0) * p).sum())
    price = float(((q0s + q1s) / 2 * (p1 - p0)).sum())
    return {"volume": volume, "mix": mix, "price": price, "new and lost": new_lost, "change": float(r1.sum() - r0.sum())}


def _by_segment(rows: pd.DataFrame, weights: np.ndarray | None = None) -> pd.DataFrame:
    w = np.ones(len(rows)) if weights is None else weights
    return pd.DataFrame({"units": rows["units"] * w, "amount": rows["amount"] * w, "segment": rows["segment"]}).groupby("segment")[["units", "amount"]].sum()


def why_moved(sales: pd.DataFrame, before: str, after: str, draws: int = 1000, seed: int = 7) -> dict:
    """`sales`: columns period, segment, units, amount, and `order` if one order covers several rows. Returns each part
    with a 95% bootstrap interval. Rows of one order are drawn together; without `order` each row is its own sale."""
    for c in ("period", "segment", "units", "amount"):
        if c not in sales.columns:
            raise StudyError(f"why did it move: column '{c}' is missing")
    if (sales["units"] <= 0).any():
        raise StudyError("why did it move: every row needs units above zero")
    a, b = sales[sales["period"] == before], sales[sales["period"] == after]
    if a.empty or b.empty:
        raise StudyError(f"why did it move: no rows for period '{before if a.empty else after}'")
    point = split(_by_segment(a), _by_segment(b))
    rng = np.random.default_rng(seed)
    codes = [pd.factorize(d["order"])[0] if "order" in d.columns else np.arange(len(d)) for d in (a, b)]
    if min(c.min() for c in codes) < 0:
        raise StudyError("why did it move: the order column has blank values")

    def drawn(d: pd.DataFrame, c: np.ndarray) -> pd.DataFrame:
        return _by_segment(d, rng.poisson(1.0, c.max() + 1)[c])

    sims = []
    for _ in range(draws):
        try:
            sims.append(split(drawn(a, codes[0]), drawn(b, codes[1])))
        except StudyError:
            continue
    if len(sims) < 0.9 * draws:
        raise StudyError("why did it move: too few sales to measure chance")
    sims = pd.DataFrame(sims)
    out = {}
    for part in (*PARTS, "change"):
        lo, hi = np.quantile(sims[part], [0.025, 0.975])
        out[part] = {"value": point[part], "low": float(lo), "high": float(hi), "could_be_chance": bool(lo <= 0 <= hi)}
    out["sales"] = {"before": int(len(a)), "after": int(len(b))}
    return out
