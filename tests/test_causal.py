import numpy as np
import pandas as pd
import pytest

from correlate.causal import test_cause as run_cause
from correlate.config import CauseQuestion, StudyError


def frame(effect: float, seed: int = 1, n: int = 6000) -> pd.DataFrame:
    """Confounded on purpose: z raises both the treatment and the outcome."""
    rng = np.random.default_rng(seed)
    z = rng.integers(0, 2, n).astype(float)
    t = (rng.random(n) < np.where(z == 1, 0.6, 0.15)).astype(float)
    y = (rng.random(n) < 1 / (1 + np.exp(-(-2 + 1.2 * z + effect * t)))).astype(int)
    return pd.DataFrame({"entity": np.arange(n), "label": y, "t": t, "z": z})


Q = CauseQuestion("t", ("z",), ("z is the only common cause",))


def test_a_planted_cause_is_recovered_and_survives():
    r = run_cause(frame(-0.8), Q, ["t", "z"], seed=1, sims=8)
    assert r["verdict"] == "effect found, survived the tests"
    assert r["low"] <= -0.8 <= r["high"]
    assert all(x["passed"] for x in r["tests"])


def test_no_cause_gives_no_effect_even_though_the_plain_comparison_shows_one():
    r = run_cause(frame(0.0), Q, ["t", "z"], seed=1, sims=8)
    assert r["naive_risk_difference"] > 0.05  # the confounder makes a fake link
    assert r["verdict"] == "no effect found"


def test_leaving_out_the_confounder_is_visible():
    r = run_cause(frame(0.0), CauseQuestion("t", (), ("nothing else",)), ["t", "z"], seed=1, sims=8)
    assert r["verdict"] != "no effect found" or r["low"] > 0  # without z the estimate is biased upward
    assert r["log_odds"] > 0.3


def test_an_unknown_feature_is_refused():
    with pytest.raises(StudyError, match="not a usable feature"):
        run_cause(frame(0.0), CauseQuestion("nope", (), ("x",)), ["t", "z"], seed=1)
