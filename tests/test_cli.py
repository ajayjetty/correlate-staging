import json

from correlate.cli import main

from .conftest import write_study


def test_check_prints_the_cut(tmp_path, capsys):
    assert main(["check", str(write_study(tmp_path))]) == 0
    out = capsys.readouterr().out
    assert "usable" in out and "train" in out


def test_a_bad_study_exits_2_with_a_message(tmp_path, capsys):
    path = write_study(tmp_path)
    raw = json.loads(path.read_text())
    raw["oops"] = 1
    path.write_text(json.dumps(raw))
    assert main(["check", str(path)]) == 2
    assert "unknown field" in capsys.readouterr().err


def test_example_writes_data_and_truth(tmp_path):
    assert main(["example", str(tmp_path / "ex"), "--customers", "200"]) == 0
    assert (tmp_path / "ex" / "truth.json").is_file()
    assert (tmp_path / "ex" / "study.json").is_file()


def test_packs_lists_none(capsys):
    assert main(["packs"]) == 0
    assert "No packs installed" in capsys.readouterr().out
