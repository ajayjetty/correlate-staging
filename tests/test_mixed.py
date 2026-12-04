import numpy as np
import pandas as pd
import pytest

from correlate.mixed import random_intercept
from correlate.stats import logit


def made_up(spread: float, seed: int = 5, n: int = 1500, m: int = 8):
    rng = np.random.default_rng(seed)
    entity = np.repeat(np.arange(n), m)
    x = 5 + 3 * rng.normal(size=n * m)
    chance = 1 / (1 + np.exp(2.5 - 0.3 * x - spread * rng.normal(size=n)[entity]))
    return (rng.random(n * m) < chance).astype(float), pd.DataFrame({"x": x}), entity


def test_recovers_the_effect_the_plain_model_shrinks():
    y, x, entity = made_up(1.5)
    fit, spread = random_intercept(y, x, entity)
    assert abs(fit.coef["x"] - 0.3) < 2.5 * fit.se["x"]
    assert abs(fit.coef["const"] + 2.5) < 2.5 * fit.se["const"]
    assert spread == pytest.approx(1.5, abs=0.15)
    assert logit(y, x, entity).coef["x"] < 0.3 - 4 * fit.se["x"]


def test_matches_the_plain_model_when_nothing_is_hidden():
    y, x, entity = made_up(0.0)
    fit, spread = random_intercept(y, x, entity)
    plain = logit(y, x, entity)
    assert spread < 0.3
    assert fit.coef["x"] == pytest.approx(plain.coef["x"], rel=0.03)
    assert fit.se["x"] == pytest.approx(plain.se["x"], rel=0.1)


def test_row_order_does_not_matter():
    y, x, entity = made_up(1.0, n=300)
    mix = np.random.default_rng(0).permutation(len(y))
    a, _ = random_intercept(y, x, entity)
    b, _ = random_intercept(y[mix], x.iloc[mix].reset_index(drop=True), entity[mix])
    assert a.coef["x"] == pytest.approx(b.coef["x"], rel=1e-4)
