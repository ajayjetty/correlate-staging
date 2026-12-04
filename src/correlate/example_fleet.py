"""Third worked example: a made-up fleet of machines with daily sensor readings. Nothing here is real.

Each week a machine fails with log-odds -5 + 0.8 x (mean vibration over the last 28 days) + 0.6 x (temperature in the
later 14 of those days minus the earlier 14). Humidity does nothing. A failure is repaired at once and wear resets.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

START = pd.Timestamp("2024-01-01")
PLANTED = {"vibration_mean": 0.8, "temperature_change": 0.6}


def _sig(v):
    return 1 / (1 + np.exp(-v))


def make(folder: str | Path, machines: int = 400, days: int = 600, seed: int = 31) -> tuple[Path, pd.DataFrame]:
    """Returns the study file and, per machine-week, the true failure chance (for checking only)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    base, wear_rate = rng.normal(-1.0, 0.6, machines), rng.uniform(0.002, 0.01, machines)
    wear = rng.uniform(0, 1, machines)
    temp_base = rng.normal(60, 3, machines)
    vib, temp, hum = (np.zeros((days, machines)) for _ in range(3))
    drift = np.zeros(machines)
    fails, truth, repair = [], [], {}
    for d in range(days):
        if d % 7 == 0 and d >= 28:
            # The same features the engine builds at a snapshot on day d: days d-28 to d-1 only.
            vm = vib[d - 28 : d].mean(axis=0)
            tc = temp[d - 14 : d].mean(axis=0) - temp[d - 28 : d - 14].mean(axis=0)
            p = _sig(-5 + 0.8 * vm + 0.6 * tc)
            truth.append(pd.DataFrame({"entity": [f"M{i:04d}" for i in range(machines)], "at": START + pd.Timedelta(days=d), "true_chance": p}))
            for i in np.where(rng.random(machines) < p)[0]:
                when = d + int(rng.integers(0, 7))
                fails.append((f"M{i:04d}", START + pd.Timedelta(days=when)))
                repair[i] = when
        for i in [i for i, when in repair.items() if when == d]:
            wear[i] = 0.0
            drift[i] = 0.0
            del repair[i]
        wear += wear_rate
        start = rng.random(machines) < 0.01
        drift = np.where(start, rng.normal(0, 0.15, machines), drift * 0.995)
        vib[d] = base + 2.5 * wear + rng.normal(0, 0.3, machines)
        temp[d] = (temp[d - 1] if d else temp_base) + drift + rng.normal(0, 0.3, machines) - 0.02 * ((temp[d - 1] if d else temp_base) - temp_base)
        hum[d] = 45 + rng.normal(0, 5, machines)
    ids = [f"M{i:04d}" for i in range(machines)]
    rows = []
    for name, arr in (("vibration", vib), ("temperature", temp), ("humidity", hum)):
        rows.append(
            pd.DataFrame(
                {
                    "id": np.tile(ids, days),
                    "time": np.repeat(pd.date_range(START, periods=days).strftime("%Y-%m-%d"), machines),
                    "sensor": name,
                    "value": arr.ravel().round(4),
                }
            )
        )
    pd.concat(rows).to_csv(folder / "readings.csv", index=False)
    pd.DataFrame({"id": ids, "installed": "2023-01-01"}).to_csv(folder / "machines.csv", index=False)
    pd.DataFrame(fails, columns=["id", "time"]).assign(time=lambda x: x["time"].dt.strftime("%Y-%m-%d")).to_csv(folder / "failures.csv", index=False)
    study = {
        "name": "Made-up fleet: which machine fails in the next 7 days",
        "entity": {"file": "machines.csv", "id": "id", "start": "installed", "tenure": False},
        "readings": {"file": "readings.csv", "time": "time", "sensor": "sensor", "value": "value"},
        "outcome": {"file": "failures.csv", "time": "time", "label": "fails in the next 7 days", "repeats": True},
        "snapshots": {
            "first": str((START + pd.Timedelta(days=28)).date()),
            "last": str((START + pd.Timedelta(days=days - 14)).date()),
            "every_days": 7,
            "lookback_days": 28,
            "horizon_days": 7,
        },
        "split": {"test_from": str((START + pd.Timedelta(days=days * 2 // 3)).date())},
    }
    (folder / "study.json").write_text(json.dumps(study, indent=2) + "\n", encoding="utf-8")
    return folder / "study.json", pd.concat(truth, ignore_index=True)
