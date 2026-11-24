import numpy as np
import pandas as pd
import pytest

from correlate import stats
from correlate.config import StudyError


def test_benjamini_hochberg_matches_hand_worked_values():
    p = np.array([0.01, 0.04, 0.03, 0.20])
    np.testing.assert_allclose(stats.bh(p), [0.04, 0.0533333, 0.0533333, 0.20], rtol=1e-5)


def test_auc_known_cases():
    assert stats.auc(np.array([0, 0, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9])) == 1.0
    assert stats.auc(np.array([0, 0, 1, 1]), np.array([0.9, 0.8, 0.2, 0.1])) == 0.0
    assert stats.auc(np.array([0, 1, 0, 1]), np.array([0.5, 0.5, 0.5, 0.5])) == 0.5


def test_logit_recovers_a_known_slope_with_clustered_errors():
    rng = np.random.default_rng(0)
    n = 20000
    x = rng.normal(size=n)
    y = (rng.random(n) < 1 / (1 + np.exp(-(-1 + 0.7 * x)))).astype(int)
    f = stats.logit(y, pd.DataFrame({"x": x}), np.arange(n) // 4)
    assert abs(f.coef["x"] - 0.7) < 3 * f.se["x"]


def test_perfect_separation_is_reported_not_hidden():
    x = np.arange(200, dtype=float)
    y = (x > 100).astype(int)
    with pytest.raises(StudyError):
        stats.logit(y, pd.DataFrame({"x": x}), np.arange(200))
