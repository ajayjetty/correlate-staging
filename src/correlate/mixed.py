"""Logistic regression with one unseen level per entity (a random intercept). Library function; not in the report.

A trait nobody recorded makes some entities likelier than others at every moment. The plain model averages over it,
which shrinks its effects toward zero. This one estimates the effect with the entity's own level held fixed, assuming
the levels are normally distributed and not tied to the features.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit, logsumexp
from scipy.stats import norm

from .config import StudyError
from .stats import Fit, check_not_redundant, logit

NODES = 20


def _loss(par: np.ndarray, y: np.ndarray, x: np.ndarray, starts: np.ndarray, sizes: np.ndarray, nodes: int) -> tuple[float, np.ndarray]:
    """Minus the log-likelihood and its slope. Rows must be sorted by entity."""
    z, w = np.polynomial.hermite_e.hermegauss(nodes)
    # numpy on macOS warns in these products although the results are finite; the fit is checked after it ends.
    with np.errstate(all="ignore"):
        eta = (x @ par[:-1])[:, None] + par[-1] * z
        by_entity = np.add.reduceat(y[:, None] * eta - np.logaddexp(0, eta), starts, axis=0) + np.log(w / w.sum())
        total = logsumexp(by_entity, axis=1)
        resid = np.repeat(np.exp(by_entity - total[:, None]), sizes, axis=0) * (y[:, None] - expit(eta))
        return -float(total.sum()), -np.append(x.T @ resid.sum(axis=1), (resid @ z).sum())


def random_intercept(y: np.ndarray, X: pd.DataFrame, groups: np.ndarray) -> tuple[Fit, float]:
    """The fit, and the spread of the entities' unseen levels on the log-odds scale."""
    plain = logit(y, X, groups)
    codes = pd.factorize(groups)[0]
    order = np.argsort(codes, kind="stable")
    sizes = np.bincount(codes)
    starts = np.append(0, np.cumsum(sizes)[:-1])
    sd, mean = X.std().replace(0.0, 1.0), X.mean()
    xs = ((X - mean) / sd).assign(const=1.0)
    check_not_redundant(xs)
    args = (np.asarray(y, float)[order], xs.to_numpy(float)[order], starts, sizes)
    b0 = plain.coef[X.columns]
    start = np.concatenate([b0 * sd, [plain.coef["const"] + (b0 * mean).sum(), 0.5]])
    n = len(y)
    res = minimize(lambda p: tuple(v / n for v in _loss(p, *args, NODES)), start, jac=True, method="BFGS", options={"gtol": 1e-7})
    if np.abs(res.jac).max() > 1e-5:
        raise StudyError("the random-intercept model did not settle on an answer")
    if abs(_loss(res.x, *args, 2 * NODES)[0] - _loss(res.x, *args, NODES)[0]) > 0.1:
        raise StudyError("the random-intercept model is not accurate here: too many outcomes per entity, or levels too far apart")
    h = 1e-4
    steps = np.eye(len(res.x)) * h
    info = np.array([(_loss(res.x + s, *args, NODES)[1] - _loss(res.x - s, *args, NODES)[1]) / (2 * h) for s in steps])
    info = (info + info.T) / 2
    if np.linalg.eigvalsh(info)[0] <= 0:
        raise StudyError("the random-intercept model cannot tell the unseen levels apart from the features in this data")
    # Back to the caller's units: slopes divide by their spread, the constant moves from the average row to zero.
    k = len(sd)
    back = np.zeros((k + 1, k + 2))
    back[0, :k], back[0, k] = -(mean / sd), 1.0
    back[1:, :k] = np.diag(1 / sd)
    names = ["const", *X.columns]
    with np.errstate(all="ignore"):
        coef = pd.Series(back @ res.x, index=names)
        se = pd.Series(np.sqrt(np.diag(back @ np.linalg.inv(info) @ back.T)), index=names)
    return Fit(coef, se, pd.Series(2 * norm.sf(np.abs(coef / se)), index=names)), abs(float(res.x[-1]))
