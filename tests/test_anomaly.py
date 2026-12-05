import numpy as np
import pandas as pd
import pytest

from correlate.anomaly import flag
from correlate.config import StudyError


def series(seed=0, days=200):
    rng = np.random.default_rng(seed)
    d = pd.date_range("2025-01-01", periods=days)
    return pd.Series(1000 * (1 + 0.2 * (d.dayofweek >= 5)) * rng.normal(1, 0.05, days), index=d)


def test_a_spike_is_flagged_and_weekends_are_not():
    s = series()
    s.iloc[150] *= 1.6
    f = flag(s)
    assert f["flagged"].loc[s.index[150]]
    assert f["flagged"].sum() <= 2


def test_flags_use_only_the_past():
    s = series()
    a = flag(s)
    t = s.copy()
    t.iloc[121:] *= 3
    b = flag(t)
    pd.testing.assert_frame_equal(a.loc[: s.index[120]], b.loc[: s.index[120]])


def test_refuses_gaps_short_series_and_blanks():
    s = series()
    with pytest.raises(StudyError, match="no missing"):
        flag(s.drop(s.index[100]))
    with pytest.raises(StudyError, match="needs more than"):
        flag(s.iloc[:50])
    with pytest.raises(StudyError, match="blank"):
        flag(s.where(s.index != s.index[90]))


def test_the_command_lists_flagged_days_and_writes_a_page(tmp_path, capsys):
    from correlate.cli import main

    s = series()
    s.iloc[150] *= 2
    pd.DataFrame({"date": s.index.strftime("%Y-%m-%d"), "spend": s.to_numpy()}).to_csv(tmp_path / "d.csv", index=False)
    assert main(["anomalies", str(tmp_path / "d.csv"), "--out", str(tmp_path / "o")]) == 0
    assert str(s.index[150].date()) in capsys.readouterr().out
    html = (tmp_path / "o" / "anomalies.html").read_text()
    assert "<script" not in html and "reason to look" in html


def test_a_closed_weekday_is_not_judged_and_an_empty_open_day_is_flagged():
    s = series()
    s[s.index.dayofweek == 5] = 0
    day = next(d for d in s.index[150:] if d.dayofweek == 2)
    s[day] = 0
    f = flag(s)
    assert not (f.index.dayofweek == 5).any() and f["flagged"].loc[day]
    assert f["flagged"].sum() <= 2


def test_an_empty_day_is_flagged_even_when_sales_are_very_uneven():
    rng = np.random.default_rng(3)
    d = pd.date_range("2025-01-01", periods=200)
    s = pd.Series(1000 * np.exp(rng.normal(0, 0.4, 200)), index=d)
    s.iloc[150] = 0
    assert flag(s)["flagged"].loc[d[150]]


def test_half_and_double_are_equally_far_away():
    s = series()
    up, down = s.copy(), s.copy()
    usual = flag(s)["usual"].iloc[100]
    up.iloc[156], down.iloc[156] = 2 * usual, usual / 2
    assert flag(up)["score"].iloc[100] == pytest.approx(-flag(down)["score"].iloc[100])
    with pytest.raises(StudyError, match="zero or more"):
        flag(s - 1200)


def test_a_closure_does_not_widen_the_band_in_the_weeks_after():
    rng = np.random.default_rng(3)
    d = pd.date_range("2025-01-01", periods=200)
    s = pd.Series(1000 * np.exp(rng.normal(0, 0.2, 200)), index=d)
    closed = s.copy()
    closed.iloc[100:111] = 0
    width = lambda f: (f["high"] / f["usual"]).loc[d[115] : d[165]]  # noqa: E731
    assert np.median(width(flag(closed)) / width(flag(s))) < 1.3
    assert flag(closed)["flagged"].loc[d[100] : d[110]].all()


def test_the_usual_follows_a_new_level_within_two_weeks():
    s = series()
    clean = flag(s)
    s.iloc[120:] *= 1.3
    f = flag(s)
    span = slice(s.index[134], s.index[150])
    assert (f["usual"].loc[span] / (1.3 * clean["usual"].loc[span])).between(0.85, 1.15).all()
    assert not f["flagged"].loc[span].any()
