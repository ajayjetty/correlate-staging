import json
import os

for var in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(var, "1")

import pytest  # noqa: E402

from correlate import example  # noqa: E402


@pytest.fixture(scope="session")
def demo_study(tmp_path_factory):
    """The worked example at full size, made once per test run."""
    return example.make(tmp_path_factory.mktemp("demo"))


def write_study(folder, **over):
    """A tiny hand-made study for unit tests. Two customers, a few events, one leaves."""
    (folder / "c.csv").write_text("id,start,plan\nA,2024-01-01,pro\nB,2024-01-01,basic\nC,2024-03-20,pro\nD,2024-01-01,pro\nE,2024-01-01,basic\n")
    (folder / "e.csv").write_text("id,time,kind\nA,2024-03-01,login\nA,2024-04-10,login\nB,2024-03-05,ticket\nB,2024-04-20,ticket\nC,2024-06-01,login\n")
    (folder / "i.csv").write_text("id,due,paid,amount\nA,2024-03-15,2024-03-14,10\nB,2024-03-15,2024-04-15,10\nB,2024-04-15,,10\n")
    (folder / "o.csv").write_text("id,left_on\nB,2024-04-20\nA,2024-05-10\n")
    study = {
        "entity": {"file": "c.csv", "id": "id", "start": "start", "attributes": {"plan": "category"}},
        "events": {"file": "e.csv", "time": "time", "kind": "kind"},
        "invoices": {"file": "i.csv", "due": "due", "paid": "paid", "amount": "amount"},
        "outcome": {"file": "o.csv", "time": "left_on", "label": "leaves"},
        "snapshots": {"first": "2024-04-01", "last": "2024-05-01", "every_days": 30, "lookback_days": 60, "horizon_days": 30},
        "split": {"test_from": "2024-05-01"},
    }
    for k, v in over.items():
        study[k] = v
    (folder / "study.json").write_text(json.dumps(study))
    return folder / "study.json"
