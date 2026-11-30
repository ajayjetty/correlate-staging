"""Cause questions: an estimate under stated assumptions, then tests that try to break it.

The study file names a treatment (a feature), the confounders to adjust for, and the assumptions in words.
The estimate is only as good as those assumptions; the tests here can expose some mistakes, never prove a cause.

Verdicts:
- "effect found, survived the tests": the interval excludes zero, the two estimators agree in sign, treated and
  untreated rows overlap, and all three refutation tests pass. Still conditional on the assumptions.
- "no effect found": the interval includes zero and the refutation tests pass.
- "not tested for cause": something failed; the reason is given. Read the estimate as association only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as sps

from .config import CauseQuestion, StudyError
from .stats import Z95, logit, predict


def flexible(df: pd.DataFrame, conf: list[str]) -> pd.DataFrame:
    """Confounders as the outcome model sees them. A number with many values is cut into ten bins by decile,
    so the adjustment does not assume a straight-line link. Few-valued columns go in as they are."""
    cols = []
    for c in conf:
        x = df[c]
        if x.nunique() > 10:
            bins = pd.qcut(x, 10, duplicates="drop", labels=False)
            cols.append(pd.get_dummies(bins, prefix=f"{c}#", drop_first=True, dtype=float))
        else:
            cols.append(x.astype(float).to_frame())
    return pd.concat(cols, axis=1) if cols else pd.DataFrame(index=df.index)


def _fit(df: pd.DataFrame, t: str, conf: list[str]) -> tuple[float, float, pd.Series]:
    X = pd.concat([df[[t]], flexible(df, conf)], axis=1)
    f = logit(df["label"].to_numpy(), X, df["entity"].to_numpy())
    return float(f.coef[t]), float(f.se[t]), f.coef


def _risk_difference(df: pd.DataFrame, t: str, conf: list[str], coef: pd.Series) -> float:
    X = pd.concat([df[[t]], flexible(df, conf)], axis=1)
    on, off = X.copy(), X.copy()
    on[t], off[t] = 1.0, 0.0
    return float(predict(coef, on).mean() - predict(coef, off).mean())


def _ipw(df: pd.DataFrame, t: str, conf: list[str]) -> tuple[float, dict]:
    tr = df[t].to_numpy()
    if conf:
        X = flexible(df, conf)
        f = logit(tr, X, df["entity"].to_numpy())
        ps = predict(f.coef, X)
    else:
        ps = np.full(len(df), tr.mean())
    outside = float(np.mean((ps < 0.01) | (ps > 0.99)))
    ps = np.clip(ps, 0.01, 0.99)
    y = df["label"].to_numpy()
    w1, w0 = tr / ps, (1 - tr) / (1 - ps)
    rd = float((w1 * y).sum() / w1.sum() - (w0 * y).sum() / w0.sum())
    overlap = {
        "share_outside_1_to_99_percent": outside,
        "treated_score_range": [float(ps[tr == 1].min()), float(ps[tr == 1].max())],
        "untreated_score_range": [float(ps[tr == 0].min()), float(ps[tr == 0].max())],
        "ok": outside <= 0.05,
    }
    return rd, overlap


def e_value(risk_ratio: float, low: float, high: float) -> tuple[float, float]:
    """VanderWeele and Ding: how strongly (as a risk ratio) an unrecorded confounder would have to be tied to both the
    treatment and the outcome to explain the estimate away; then the same for the interval's end nearest 1."""

    def one(r: float) -> float:
        r = 1 / r if r < 1 else r
        return float(r + np.sqrt(r * (r - 1)))

    nearest = 1.0 if low <= 1 <= high else (low if low > 1 else high)
    return one(risk_ratio), one(nearest)


def check_question(q: CauseQuestion, feature_names: list[str]) -> None:
    for name in (q.treatment, *q.confounders):
        if name not in feature_names:
            raise StudyError(f"cause question: '{name}' is not a usable feature. Usable features are: {', '.join(feature_names)}")


def test_cause(rows: pd.DataFrame, q: CauseQuestion, feature_names: list[str], seed: int, sims: int = 20) -> dict:
    check_question(q, feature_names)
    t = "__treated"
    df = rows[["entity", "label", q.treatment, *q.confounders]].copy()
    df[t] = (df[q.treatment] > 0).astype(float)
    conf = list(q.confounders)
    if df[t].nunique() < 2:
        raise StudyError(f"cause question: '{q.treatment}' is never or always present, so nothing can be compared")
    rng = np.random.default_rng(seed)

    naive_rd = float(df.loc[df[t] == 1, "label"].mean() - df.loc[df[t] == 0, "label"].mean())
    est, se, coef = _fit(df, t, conf)
    rd = _risk_difference(df, t, conf, coef)
    ipw_rd, overlap = _ipw(df, t, conf)

    placebo = []
    for _ in range(sims):
        d = df.copy()
        d[t] = rng.permutation(d[t].to_numpy())
        b, s, _c = _fit(d, t, conf)
        placebo.append((b, s))
    random_cause = []
    for _ in range(sims // 2):
        d = df.copy()
        d["__noise"] = rng.normal(size=len(d))
        random_cause.append(_fit(d, t, [*conf, "__noise"])[0])
    ents = df["entity"].unique()
    subset = []
    for _ in range(sims):
        keep = set(rng.choice(ents, size=int(0.8 * len(ents)), replace=False))
        subset.append(_fit(df[df["entity"].isin(keep)], t, conf)[0])
    leave_out = {c: _fit(df, t, [x for x in conf if x != c])[0] for c in conf}

    # Each test judges every run, not an average of runs: an average of 20 runs is far steadier than one run and
    # would almost never fail.
    placebo_out = sum(abs(b) > Z95 * s for b, s in placebo)
    # A correct placebo still excludes zero in 5% of runs by chance. The limit is the count that chance alone stays
    # at or under 99% of the time (4 of 20).
    placebo_limit = int(sps.binom.ppf(0.99, sims, 0.05))
    cause_move = max(abs(v - est) for v in random_cause)
    subset_move = float(np.quantile([abs(v - est) for v in subset], 0.9))
    # An 80 percent sample's estimate differs from the full one by about half a standard error (sqrt(1/0.8 - 1)).
    # The limit is three times that spread, so a sound estimate fails only by a very rare chance.
    subset_limit = 1.5 * se
    tests = [
        {
            "name": "placebo treatment",
            "what": f"the treatment is shuffled at random across rows, {sims} times; at most {placebo_limit} shuffled estimates may have an interval that excludes zero (chance alone stays within that 99% of the time)",
            "result": f"{placebo_out} of {sims} excluded zero",
            "estimate": float(np.mean([b for b, _ in placebo])),
            "passed": bool(placebo_out <= placebo_limit),
        },
        {
            "name": "random extra confounder",
            "what": f"a column of random noise is added as a confounder, {sims // 2} times; no estimate may move by more than half a standard error",
            "result": f"largest move {cause_move:.3f}, limit {0.5 * se:.3f}",
            "estimate": float(np.mean(random_cause)),
            "passed": bool(cause_move < 0.5 * se),
        },
        {
            "name": "80 percent of entities",
            "what": f"the estimate is redone on random 80 percent samples of entities, {sims} times; nine in ten must stay within 1.5 standard errors (three times the spread such samples have by chance)",
            "result": f"nine in ten moved at most {subset_move:.3f}, limit {subset_limit:.3f}",
            "estimate": float(np.mean(subset)),
            "passed": bool(subset_move < subset_limit),
        },
    ]
    low, high = est - Z95 * se, est + Z95 * se
    # Odds ratio turned into an approximate risk ratio: as it is for a rare outcome, its square root otherwise.
    rare = df["label"].mean() < 0.15
    to_rr = (lambda b: float(np.exp(b))) if rare else (lambda b: float(np.exp(b / 2)))
    e_point, e_limit = e_value(to_rr(est), to_rr(low), to_rr(high))
    refuted = [x["name"] for x in tests if not x["passed"]]
    reasons = []
    if refuted:
        reasons.append("failed: " + ", ".join(refuted))
    if not overlap["ok"]:
        reasons.append("treated and untreated rows do not overlap enough to compare")
    excludes_zero = low > 0 or high < 0
    if excludes_zero and np.sign(ipw_rd) != np.sign(rd):
        reasons.append("the two estimators disagree in direction")
    if reasons:
        verdict = "not tested for cause"
    elif excludes_zero:
        verdict = "effect found, survived the tests"
    else:
        verdict = "no effect found"
    return {
        "treatment": q.treatment,
        "confounders": conf,
        "assumptions": list(q.assumptions),
        "rows": int(len(df)),
        "treated_rows": int(df[t].sum()),
        "e_value": e_point,
        "e_value_interval": e_limit,
        "log_odds": est,
        "low": low,
        "high": high,
        "odds_ratio": float(np.exp(est)),
        "or_low": float(np.exp(low)),
        "or_high": float(np.exp(high)),
        "risk_difference": rd,
        "risk_difference_ipw": ipw_rd,
        "naive_risk_difference": naive_rd,
        "overlap": overlap,
        "tests": tests,
        "leave_one_confounder_out": leave_out,
        "verdict": verdict,
        "reasons": reasons,
    }
