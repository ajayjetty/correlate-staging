import pandas as pd
import pytest

from correlate.config import StudyError
from correlate.value import alive, season_clock, summarise, value


def test_no_repeat_purchase_means_still_active():
    c = pd.DataFrame({"x": [0.0, 3.0], "t_x": [0.0, 5.0], "T": [30.0, 30.0]})
    p = {k: {"value": v} for k, v in {"r": 0.25, "alpha": 4, "a": 0.8, "b": 2.5}.items()}
    a = alive(c, p)
    assert a[0] == 1.0 and 0 < a[1] < 1


def test_only_purchases_before_the_end_are_used():
    import sys

    sys.path.insert(0, "scripts")
    from value_sweep import END, make

    d = make(5, n=1500)
    c1, _ = value(d, END)
    changed = d.copy()
    changed.loc[changed["time"] >= END, "amount"] *= 10
    later = changed[changed["time"] >= END].assign(time=lambda x: x["time"] + pd.Timedelta(days=3))
    c2, _ = value(pd.concat([changed[changed["time"] < END], later, later]), END)
    pd.testing.assert_frame_equal(c1, c2)


def test_too_few_repeat_buyers_are_refused():
    d = pd.DataFrame({"id": range(50), "time": pd.Timestamp("2024-01-01"), "amount": 10.0})
    with pytest.raises(StudyError, match="fewer than 30"):
        value(d, pd.Timestamp("2024-06-01"))
    assert summarise(d, pd.Timestamp("2024-06-01"))["x"].sum() == 0


def test_the_command_prints_segments_and_writes_per_customer_values(tmp_path, capsys):
    import sys

    sys.path.insert(0, "scripts")
    from value_sweep import END, make

    from correlate.cli import main

    d = make(9, n=1500)
    d = d[d["time"] < END]
    d.assign(time=d["time"].dt.strftime("%Y-%m-%d"))[["id", "time", "amount"]].to_csv(tmp_path / "p.csv", index=False)
    assert main(["value", str(tmp_path / "p.csv"), "--out", str(tmp_path / "o")]) == 0
    out = capsys.readouterr().out
    assert "top 10%" in out and "quietly stop" in out
    assert len(pd.read_csv(tmp_path / "o" / "customer-value.csv")) > 1000
    html = (tmp_path / "o" / "customer-value.html").read_text()
    assert "<script" not in html and "likely between" in html and "quietly stop" in html


def test_the_range_for_the_totals_holds_the_expected_total_and_is_repeatable():
    import sys

    sys.path.insert(0, "scripts")
    from value_sweep import END, make

    from correlate.value import totals

    c, fit = value(make(11, n=1500), END)
    t = fit["totals"]
    assert t["purchases"]["low"] < c["purchases_next"].sum() < t["purchases"]["high"]
    assert t["spend"]["low"] < c["value_next"].sum() < t["spend"]["high"]
    assert t == totals(c, fit["buying"], fit["spend"], fit["weeks_ahead"])


def test_the_season_clock_runs_faster_in_busy_months_and_sees_only_the_past():
    days = pd.date_range("2024-01-01", "2025-12-31")
    each = pd.Series(1, index=days).where(days.month != 12, 3)
    d = pd.DataFrame({"time": days.repeat(each), "id": 1, "amount": 1.0})
    end = pd.Timestamp("2025-06-01")
    clock = season_clock(d, end, 26)
    speed = clock.diff().dropna() * 7
    assert speed[pd.Timestamp("2025-12-01")] / speed[pd.Timestamp("2025-07-10")] == pytest.approx(3)
    assert speed["2024-06-02":"2025-05-31"].mean() == pytest.approx(1, abs=0.01)
    pd.testing.assert_series_equal(clock, season_clock(d[d["time"] < end], end, 26))
    with pytest.raises(StudyError, match="full year"):
        season_clock(d, pd.Timestamp("2024-10-01"), 26)
