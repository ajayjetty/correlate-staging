import numpy as np
import pandas as pd
import pytest

from correlate.config import StudyError
from correlate.drivers import split, why_moved


def seg(**kw):
    return pd.DataFrame({k: v for k, v in kw.items()}, index=["a", "b", "c"][: len(kw["units"])])


def test_hand_worked_two_segments():
    # Before: a 10 units at 2, b 10 at 4 (40 + 20 = 60). After: a 10 at 2, b 20 at 5 (20 + 100 = 120).
    r = split(seg(units=[10, 10], amount=[20, 40]), seg(units=[10, 20], amount=[20, 100]))
    # Average prices 2 and 4.5, average shares 5/12 and 7/12. volume: 10 * (5/12 * 2 + 7/12 * 4.5) = 415/12.
    # mix: 25 * (-1/6 * 2 + 1/6 * 4.5) = 125/12. price: 15 * (5 - 4) = 15.
    assert r["volume"] == pytest.approx(415 / 12, abs=1e-9)
    assert r["mix"] == pytest.approx(125 / 12, abs=1e-9)
    assert r["price"] == pytest.approx(15, abs=1e-9)
    assert r["new and lost"] == 0
    assert r["volume"] + r["mix"] + r["price"] + r["new and lost"] == pytest.approx(r["change"], abs=1e-9) == 60


def test_new_and_lost_segments_are_their_own_part():
    r = split(seg(units=[10, 5], amount=[20, 50]), pd.DataFrame({"units": [10, 3], "amount": [20, 33]}, index=["a", "c"]))
    assert r["new and lost"] == pytest.approx(33 - 50)
    assert sum(r[k] for k in ("volume", "mix", "price", "new and lost")) == pytest.approx(r["change"])


def test_refuses_what_it_cannot_split():
    with pytest.raises(StudyError, match="both periods"):
        split(seg(units=[1], amount=[1]), pd.DataFrame({"units": [1], "amount": [1]}, index=["z"]))
    with pytest.raises(StudyError, match="missing"):
        why_moved(pd.DataFrame({"period": [1]}), 1, 2)


def test_a_price_rise_is_found_and_no_change_could_be_chance():
    rng = np.random.default_rng(1)

    def sales(period, rise):
        s = rng.choice(["a", "b"], 2000)
        u = rng.integers(1, 5, 2000)
        return pd.DataFrame({"period": period, "segment": s, "units": u, "amount": u * np.where(s == "a", 10, 20 * rise) * rng.uniform(0.9, 1.1, 2000)})

    up = why_moved(pd.concat([sales("q1", 1.0), sales("q2", 1.1)]), "q1", "q2", draws=300)
    assert not up["price"]["could_be_chance"] and up["price"]["value"] > 0
    flat = why_moved(pd.concat([sales("q1", 1.0), sales("q2", 1.0)]), "q1", "q2", draws=300)
    assert flat["price"]["could_be_chance"]


def test_the_command_splits_a_csv_and_names_missing_columns(tmp_path, capsys):
    from correlate.cli import main

    rows = [("Q1", "a", 10, 20), ("Q1", "b", 10, 40), ("Q2", "a", 10, 20), ("Q2", "b", 20, 100)] * 30
    pd.DataFrame(rows, columns=["quarter", "product", "qty", "revenue"]).to_csv(tmp_path / "s.csv", index=False)
    args = [
        "why-moved",
        str(tmp_path / "s.csv"),
        "--before",
        "Q1",
        "--after",
        "Q2",
        "--period",
        "quarter",
        "--segment",
        "product",
        "--units",
        "qty",
        "--amount",
        "revenue",
    ]
    assert main(args) == 0
    out = capsys.readouterr().out
    assert "+1,800.00" in out and "volume" in out and "+1,037.50" in out and "do not say why" in out
    assert main(args[:6]) == 2
    assert "Columns are: quarter, product, qty, revenue" in capsys.readouterr().err


def test_the_report_page_is_labelled_and_runs_no_code(tmp_path):
    from correlate.cli import main

    rows = [("Q1", "a", 10, 20), ("Q1", "b", 10, 40), ("Q2", "a", 10, 20), ("Q2", "b", 20, 100)] * 30
    pd.DataFrame(rows, columns=["period", "segment", "units", "amount"]).to_csv(tmp_path / "s.csv", index=False)
    assert main(["why-moved", str(tmp_path / "s.csv"), "--before", "Q1", "--after", "Q2", "--out", str(tmp_path / "o")]) == 0
    html = (tmp_path / "o" / "why-moved.html").read_text()
    assert "<script" not in html and "<figcaption>" in html and 'aria-label="' in html and "do not say why" in html


def test_swapping_the_periods_swaps_the_signs():
    a, b = seg(units=[10, 10], amount=[20, 40]), seg(units=[10, 20], amount=[20, 100])
    there, back = split(a, b), split(b, a)
    assert all(there[k] == pytest.approx(-back[k], abs=1e-9) for k in there)


def test_rows_of_one_order_are_drawn_together():
    rng = np.random.default_rng(2)
    order = np.repeat(np.arange(200), 20)
    size = np.repeat(rng.integers(1, 10, 200), 20)
    rows = pd.DataFrame({"period": order % 2, "segment": "a", "units": size, "amount": size * 2.0, "order": order})
    width = {}
    for name, d in (("orders", rows), ("rows", rows.drop(columns="order"))):
        r = why_moved(d, 0, 1, draws=400)["change"]
        width[name] = r["high"] - r["low"]
    # 20 equal rows to an order: the true range is about the square root of 20 (4.5) times wider.
    assert 3.6 < width["orders"] / width["rows"] < 5.4
