import dataclasses

import pandas as pd

from correlate.config import load_study
from correlate.example_fleet import make
from correlate.history import Tables, read_tables
from correlate.panel import build_panel


def test_readings_features_use_only_the_past(tmp_path):
    path, _ = make(tmp_path, machines=40, days=200)
    study = load_study(path)
    t = read_tables(study)
    full = build_panel(study, t, []).rows
    at = sorted(full["at"].unique())[10]
    cut = dataclasses.replace(t, readings=t.readings[t.readings["time"] < at])
    part = build_panel(study, Tables(t.entities, None, None, t.outcomes, cut.readings), []).rows
    cols = [c for c in full.columns if c.startswith(("vibration", "temperature", "humidity"))]
    a = full[full["at"] == at].set_index("entity")[cols]
    b = part[part["at"] == at].set_index("entity")[cols]
    pd.testing.assert_frame_equal(a, b)
    assert {"vibration_mean", "temperature_change", "humidity_mean"} <= set(full.columns)
