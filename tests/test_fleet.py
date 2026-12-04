import pandas as pd

from correlate.config import load_study
from correlate.example_fleet import make
from correlate.features import reading_features
from correlate.history import Tables, read_tables, view_before
from correlate.panel import build_panel


def test_readings_features_use_only_the_past(tmp_path):
    path, _ = make(tmp_path, machines=40, days=200)
    study = load_study(path)
    t = read_tables(study)
    full = build_panel(study, t, []).rows
    assert {"vibration_mean", "temperature_change", "humidity_mean"} <= set(full.columns)
    sensors = ["humidity", "temperature", "vibration"]
    for at in sorted(full["at"].unique())[2::5]:
        at = pd.Timestamp(at)
        past = Tables(t.entities, None, None, t.outcomes, t.readings[t.readings["time"] < at])
        a = reading_features(view_before(t, at), pd.Timedelta(days=28), sensors)
        b = reading_features(view_before(past, at), pd.Timedelta(days=28), sensors)
        pd.testing.assert_frame_equal(a, b)
        mine = full[full["at"] == at].set_index("entity")[a.columns]
        pd.testing.assert_frame_equal(mine, a.loc[mine.index], check_names=False)
