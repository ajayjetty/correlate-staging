import json

import pytest

from correlate.config import StudyError, load_study

from .conftest import write_study


def test_good_study_loads(tmp_path):
    s = load_study(write_study(tmp_path))
    assert s.snapshots.every_days == 30
    assert s.outcome.repeats is False


@pytest.mark.parametrize(
    "change,message",
    [
        ({"extra": 1}, "unknown field"),
        ({"snapshots": {"first": "2024-13-01", "last": "2024-05-01", "every_days": 30, "lookback_days": 60, "horizon_days": 30}}, "not a date"),
        ({"snapshots": {"first": "2024-04-01", "last": "2024-05-01", "every_days": 0, "lookback_days": 60, "horizon_days": 30}}, "whole number"),
        ({"split": {"test_from": "2023-01-01"}}, "split.test_from"),
        ({"causes": [{"treatment": "x", "confounders": [], "assumptions": []}]}, "assumptions written down"),
        ({"outcome": {"file": "nope.csv", "time": "t", "label": "x"}}, "file not found"),
    ],
)
def test_bad_study_is_refused_in_plain_words(tmp_path, change, message):
    path = write_study(tmp_path)
    raw = json.loads(path.read_text())
    raw.update(change)
    path.write_text(json.dumps(raw))
    with pytest.raises(StudyError, match=message):
        load_study(path)


def test_attribute_kind_must_be_known(tmp_path):
    path = write_study(tmp_path, entity={"file": "c.csv", "id": "id", "start": "start", "attributes": {"plan": "text"}})
    with pytest.raises(StudyError, match="'number' or 'category'"):
        load_study(path)
