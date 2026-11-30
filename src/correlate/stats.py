"""What moves with the outcome, and how well it can be predicted. Everything here is association, not cause.

Each snapshot row is one entity at one moment, and one entity appears at many moments, so rows are not
independent. Every interval and p-value here uses standard errors clustered by entity for that reason.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats as sps

from .config import StudyError

Z95 = float(sps.norm.ppf(0.975))
MIN_OUTCOMES = 10  # fewest outcome rows each period needs before anything is fitted; stated in docs/METHODS.md


def is_yes_no(x: pd.Series) -> bool:
    return bool(set(np.unique(x.to_numpy())) <= {0.0, 1.0})


def check_enough(rows: pd.DataFrame) -> None:
    for part, name in (("train", "earlier (training)"), ("test", "later (test)")):
        n = int(rows.loc[rows["part"] == part, "label"].sum())
        if n < MIN_OUTCOMES:
            raise StudyError(
                f"the {name} period has {n} outcome row(s); at least {MIN_OUTCOMES} are needed to estimate anything. "
                "Use a longer period, a longer horizon or more entities"
            )


@dataclass(frozen=True)
class Fit:
    coef: pd.Series
    se: pd.Series
    p: pd.Series


def check_not_redundant(Xc: pd.DataFrame) -> None:
    """Refuse columns that are an exact mix of others: their separate effects cannot be told apart."""
    unit = Xc.to_numpy(dtype=float)
    unit = unit / np.sqrt((unit**2).sum(axis=0)).clip(min=1e-300)
    _, s, v = np.linalg.svd(unit, full_matrices=False)
    if s[-1] < 1e-7 * s[0]:
        names = [c for c, w in zip(Xc.columns, v[-1]) if abs(w) > 0.05 and c != "const"]
        raise StudyError(f"these features carry exactly the same information, so their effects cannot be separated: {', '.join(names)}. Leave one out")


def logit(y: np.ndarray, X: pd.DataFrame, groups: np.ndarray) -> Fit:
    """Logistic regression with an intercept and entity-clustered standard errors."""
    sd = X.std().replace(0.0, 1.0)
    Xc = sm.add_constant(X / sd, has_constant="add")
    check_not_redundant(Xc)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            res = sm.Logit(y, Xc).fit(disp=0, maxiter=200, cov_type="cluster", cov_kwds={"groups": groups})
        except (np.linalg.LinAlgError, ValueError) as e:
            raise StudyError(
                f"the model could not be fitted ({e}). Two features may carry the same information, or one may predict the outcome perfectly"
            ) from e
    if not res.mle_retvals.get("converged", True):
        raise StudyError("the model did not settle on an answer. A feature may predict the outcome perfectly; check it is known before the snapshot")
    back = pd.concat([pd.Series({"const": 1.0}), sd])[res.params.index]
    return Fit(res.params / back, res.bse / back, res.pvalues)


def bh(p: np.ndarray) -> np.ndarray:
    """Benjamini-Hochberg adjusted p-values (false discovery rate), so testing many features is accounted for."""
    p = np.asarray(p, float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order] * n / np.arange(1, n + 1)
    adj = np.minimum.accumulate(ranked[::-1])[::-1]
    out = np.empty(n)
    out[order] = np.minimum(adj, 1.0)
    return out


def auc(y: np.ndarray, score: np.ndarray) -> float:
    """Area under the ROC curve: the chance a random positive row scores above a random negative row."""
    y = np.asarray(y)
    pos, neg = y == 1, y == 0
    if pos.sum() == 0 or neg.sum() == 0:
        return float("nan")
    ranks = sps.rankdata(score)
    return float((ranks[pos].sum() - pos.sum() * (pos.sum() + 1) / 2) / (pos.sum() * neg.sum()))


def roc_points(y: np.ndarray, score: np.ndarray, n: int = 50) -> list[tuple[float, float]]:
    pts = [(0.0, 0.0)]
    for th in np.quantile(score, np.linspace(1, 0, n)):
        pred = score >= th
        tpr = float((pred & (y == 1)).sum() / max((y == 1).sum(), 1))
        fpr = float((pred & (y == 0)).sum() / max((y == 0).sum(), 1))
        pts.append((fpr, tpr))
    pts.append((1.0, 1.0))
    return pts


def associations(rows: pd.DataFrame, names: list[str], alpha: float = 0.05) -> list[dict]:
    """One feature at a time, on training rows, then checked again on the later test rows."""
    train, test = rows[rows["part"] == "train"], rows[rows["part"] == "test"]
    out = []
    for name in names:
        # A yes/no feature is compared yes against no; a number is compared per standard deviation.
        yes_no = is_yes_no(rows[name])
        sd = 1.0 if yes_no else float(train[name].std())
        res = {}
        for part, df in (("train", train), ("test", test)):
            if df[name].std() == 0:
                res[part] = None
                continue
            f = logit(df["label"].to_numpy(), (df[[name]] / sd), df["entity"].to_numpy())
            b, s = float(f.coef[name]), float(f.se[name])
            res[part] = {"odds_ratio_per_sd": float(np.exp(b)), "low": float(np.exp(b - Z95 * s)), "high": float(np.exp(b + Z95 * s)), "p": float(f.p[name])}
        out.append({"feature": name, "sd": sd, "yes_no": yes_no, "train": res["train"], "test": res["test"]})
    q = bh([a["train"]["p"] if a["train"] else 1.0 for a in out])
    for a, qv in zip(out, q):
        a["q_train"] = float(qv)
        t, s = a["train"], a["test"]
        found = t is not None and qv < alpha
        held = found and s is not None and s["p"] < alpha and (np.log(s["odds_ratio_per_sd"]) * np.log(t["odds_ratio_per_sd"]) > 0)
        a["verdict"] = "held up in the later period" if held else ("seen in training only" if found else "no clear link")
        a["direction"] = None if t is None else ("higher" if t["odds_ratio_per_sd"] > 1 else "lower")
    return out


def adjusted(rows: pd.DataFrame, names: list[str]) -> dict:
    """All features together on training rows: each one's link with the others held fixed."""
    train = rows[rows["part"] == "train"]
    sds = pd.Series({n: 1.0 if is_yes_no(rows[n]) else float(train[n].std()) for n in names})
    f = logit(train["label"].to_numpy(), train[names], train["entity"].to_numpy())
    out = {}
    for n in names:
        b, s = float(f.coef[n]), float(f.se[n])
        out[n] = {
            "log_odds_per_unit": b,
            "low_per_unit": b - Z95 * s,
            "high_per_unit": b + Z95 * s,
            "p": float(f.p[n]),
            "odds_ratio_per_sd": float(np.exp(b * sds[n])),
            "low": float(np.exp((b - Z95 * s) * sds[n])),
            "high": float(np.exp((b + Z95 * s) * sds[n])),
        }
    return {"terms": out, "coef": f.coef}


def predict(coef: pd.Series, X: pd.DataFrame) -> np.ndarray:
    names = coef.index.drop("const")
    z = coef["const"] + (X[names].to_numpy(dtype=float) * coef[names].to_numpy()).sum(axis=1)
    return 1 / (1 + np.exp(-z))


def prediction(rows: pd.DataFrame, names: list[str], coef: pd.Series, seed: int, reps: int = 200) -> dict:
    """Fit on the earlier period, score the later one. The test rows were never used to fit anything."""
    test = rows[rows["part"] == "test"]
    y = test["label"].to_numpy()
    p = predict(coef, test)
    a = auc(y, p)
    rng = np.random.default_rng(seed)
    ents = test["entity"].unique()
    by = {e: idx for e, idx in test.groupby("entity").indices.items()}
    boots = []
    for _ in range(reps):
        pick = rng.choice(ents, size=len(ents), replace=True)
        idx = np.concatenate([by[e] for e in pick])
        v = auc(y[idx], p[idx])
        if not np.isnan(v):
            boots.append(v)
    base = float(rows.loc[rows["part"] == "train", "label"].mean())
    brier = float(np.mean((p - y) ** 2))
    brier_base = float(np.mean((base - y) ** 2))
    bins = pd.qcut(p, 10, duplicates="drop")
    cal = pd.DataFrame({"p": p, "y": y}).groupby(bins, observed=True).agg(predicted=("p", "mean"), observed=("y", "mean"), n=("y", "size"))
    single = {n: auc(y, test[n].to_numpy()) for n in names}
    suspicious = sorted(n for n, v in single.items() if not np.isnan(v) and max(v, 1 - v) > 0.95)
    return {
        "auc": a,
        "auc_low": float(np.quantile(boots, 0.025)),
        "auc_high": float(np.quantile(boots, 0.975)),
        "test_rows": int(len(test)),
        "test_rate": float(y.mean()),
        "train_rate": base,
        "brier": brier,
        "brier_base_rate": brier_base,
        "calibration": [{"predicted": float(r.predicted), "observed": float(r.observed), "n": int(r.n)} for r in cal.itertuples()],
        "roc": roc_points(y, p),
        "suspicious_features": suspicious,
    }
