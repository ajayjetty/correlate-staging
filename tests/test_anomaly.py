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
