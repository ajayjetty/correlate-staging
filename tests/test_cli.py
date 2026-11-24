import json

from correlate.cli import main

from .conftest import write_study


def test_check_prints_the_cut(tmp_path, capsys):
    assert main(["example", str(tmp_path / "ex"), "--customers", "300"]) == 0
    assert main(["check", str(tmp_path / "ex" / "study.json")]) == 0
    out = capsys.readouterr().out
    assert "usable" in out and "train" in out


def test_check_refuses_too_few_outcomes_like_run_does(tmp_path, capsys):
    assert main(["check", str(write_study(tmp_path))]) == 2
    assert "at least 10 are needed" in capsys.readouterr().err


def test_check_refuses_a_cause_question_on_a_missing_feature(tmp_path, capsys):
    main(["example", str(tmp_path / "ex"), "--customers", "300"])
    path = tmp_path / "ex" / "study.json"
    raw = json.loads(path.read_text())
    raw["causes"][0]["treatment"] = "no_such_feature"
    path.write_text(json.dumps(raw))
    assert main(["check", str(path)]) == 2
    assert "not a usable feature" in capsys.readouterr().err


def test_an_output_path_that_is_a_file_is_refused_before_any_work(tmp_path, capsys):
    f = tmp_path / "taken"
    f.write_text("x")
    assert main(["run", str(write_study(tmp_path)), "--out", str(f)]) == 2
    assert "is a file, not a folder" in capsys.readouterr().err
    assert main(["demo", "--out", str(f)]) == 2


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


def test_a_folder_that_cannot_be_made_is_reported_in_words(tmp_path, capsys):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    assert main(["example", str(blocker / "inside")]) == 2
    err = capsys.readouterr().err
    assert "Traceback" not in err and "inside" in err
