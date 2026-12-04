import numpy as np
import pandas as pd
import pytest

from correlate.config import StudyError
from correlate.impact import ab, promotion


def test_ab_hand_worked():
    r = ab(pd.Series([0, 0, 1, 1]), pd.Series([1, 1, 1, 0]))
    assert r["difference"] == pytest.approx(0.25)
    assert r["high"] - r["difference"] == pytest.approx(1.959964 * np.sqrt(1 / 3 / 4 + 0.25 / 4), rel=1e-5)


def test_promotion_two_by_two_is_exact():
    rows = []
    for unit, t in (("a", 0), ("b", 1)):
        for p in range(6):
            rows.append((unit, p, t, 10 + p + (5 if t else 0) + (3 if t and p >= 4 else 0)))
    r = promotion(pd.DataFrame(rows, columns=["unit", "period", "treated", "y"]).iloc[[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]], 4, log=False)
    assert r["effect"] == pytest.approx(3, abs=1e-9)


def test_promotion_refuses_unfair_inputs():
    d = pd.DataFrame({"unit": ["a", "a", "b", "b"], "period": [0, 1, 0, 1], "treated": [0, 1, 1, 1], "y": 1.0})
    with pytest.raises(StudyError, match="same in every period"):
        promotion(d, 1)
    d["treated"] = [0, 0, 1, 1]
    with pytest.raises(StudyError, match="at least 4 periods"):
        promotion(d, 1)


def test_the_commands_print_the_estimate_and_its_condition(tmp_path, capsys):
    from correlate.cli import main

    rng = np.random.default_rng(3)
    pd.DataFrame({"group": ["old"] * 400 + ["new"] * 400, "value": np.r_[rng.random(400) < 0.1, rng.random(400) < 0.3].astype(int)}).to_csv(
        tmp_path / "t.csv", index=False
    )
    assert main(["test-result", str(tmp_path / "t.csv"), "--a", "old", "--b", "new"]) == 0
    assert "More than chance" in capsys.readouterr().out
    assert main(["test-result", str(tmp_path / "t.csv"), "--a", "old", "--b", "x"]) == 2
    rows = [(u, p, int(u < 5), 100 * (1.1 if u < 5 and p >= 6 else 1) * rng.uniform(0.95, 1.05)) for u in range(15) for p in range(10)]
    pd.DataFrame(rows, columns=["unit", "period", "treated", "value"]).to_csv(tmp_path / "p.csv", index=False)
    assert main(["promotion", str(tmp_path / "p.csv"), "--start", "6"]) == 0
    assert "would have moved together" in capsys.readouterr().out
    out = str(tmp_path / "o")
    assert main(["test-result", str(tmp_path / "t.csv"), "--a", "old", "--b", "new", "--out", out]) == 0
    assert main(["promotion", str(tmp_path / "p.csv"), "--start", "6", "--out", out]) == 0
    for name, words in (("test-result.html", "at random"), ("promotion.html", "would have moved together")):
        html = (tmp_path / "o" / name).read_text()
        assert "<script" not in html and "<figcaption>" in html and 'aria-label="' in html and words in html
