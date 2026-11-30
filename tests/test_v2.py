"""V2 tasks 22, 26 and 28. Criteria: docs/V2-CRITERIA.md."""

import numpy as np
import pandas as pd
import pytest

from correlate.causal import e_value
from correlate.config import StudyError, load_study
from correlate.history import read_tables
from correlate.panel import build_panel
from correlate.report import render
from correlate.run import run
from correlate.survival import hazard


def spells(seed=1, n=500):
    rng = np.random.default_rng(seed)
    out = []
    for e in range(n):
        for m in range(12):
            x = rng.normal()
            wait = rng.exponential(1 / (0.05 * np.exp(0.6 * x)))
            out.append((e, float(m), m + min(wait, 1.0), int(wait < 1), x))
            if wait < 1:
                break
    return pd.DataFrame(out, columns=["entity", "start", "stop", "event", "x"])


def test_hazard_matches_a_directly_coded_likelihood():
    d = spells()
    x, s, e = (d[c].to_numpy() for c in ("x", "start", "stop"))
    b = 0.0
    for _ in range(20):
        g = h = 0.0
        for i in np.where(d["event"] == 1)[0]:
            r = (s < e[i]) & (e >= e[i])
            w = np.exp(x[r] * b)
            m = (w * x[r]).sum() / w.sum()
            g += x[i] - m
            h += (w * x[r] ** 2).sum() / w.sum() - m**2
        b += g / h
    assert hazard(d, ["x"])["x"]["log_hazard"] == pytest.approx(b, abs=1e-6)


def test_overlapping_spells_are_refused():
    d = spells(n=20)
    with pytest.raises(StudyError, match="overlap"):
        hazard(pd.concat([d, d]), ["x"])


def test_e_value_hand_worked():
    want = 2 + np.sqrt(2)
    assert e_value(2, 1.5, 3)[0] == pytest.approx(want, abs=1e-9)
    assert e_value(0.5, 0.4, 0.8)[0] == pytest.approx(want, abs=1e-9)
    assert e_value(1, 0.5, 2) == (1.0, 1.0)
    assert e_value(2, 0.9, 3)[1] == 1.0
    assert e_value(0.5, 0.4, 0.8)[1] == pytest.approx(1.25 + np.sqrt(1.25 * 0.25), abs=1e-9)


def test_rate_chart_is_labelled_and_matches_the_rows(demo_study):
    study = load_study(demo_study)
    r = run(study)
    rows = build_panel(study, read_tables(study), []).rows
    assert [p["rate"] for p in r["rate_over_time"]] == list(rows.groupby("at")["label"].mean())
    fig = [f for f in render(r).split("<figure>") if "Outcome rate at each snapshot" in f][0]
    assert "snapshot moment" in fig and "share with the outcome" in fig and "<figcaption>" in fig


def test_redundant_columns_are_named():
    from correlate.stats import logit

    rng = np.random.default_rng(0)
    x = rng.normal(size=500)
    with pytest.raises(StudyError, match="a, b"):
        logit((rng.random(500) < 0.4).astype(int), pd.DataFrame({"a": x, "b": 60 * x, "c": rng.normal(size=500)}), np.arange(500))


def test_survival_curve_hand_worked():
    from correlate.survival import survival_curve

    c = survival_curve(pd.Series([1, 2, 2, 3, 4]), pd.Series([1, 1, 0, 0, 1]))
    assert list(c["time"]) == [1, 2, 4] and list(c["at_risk"]) == [5, 4, 1]
    np.testing.assert_allclose(c["share"], [0.8, 0.6, 0.0])
    with pytest.raises(StudyError):
        survival_curve(pd.Series([0.0]), pd.Series([1]))
