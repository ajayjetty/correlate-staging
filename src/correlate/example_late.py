"""Second worked example: made-up customers who sometimes pay late. The outcome repeats. Nothing here is real.

Planted on the log-odds that the next invoice is paid late: +0.4 per complaint and +0.6 per late invoice in the last
90 days. Chats do nothing. There is no hidden trait.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .example import START, STEP, _sig

PLANTED = {"complaint_count": 0.4, "late_invoices": 0.6}


def make(folder: str | Path, customers: int = 800, steps: int = 30, seed: int = 21) -> Path:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    ids = np.array([f"P{i:05d}" for i in range(customers)])
    complaints, late = np.zeros((steps, customers)), np.zeros((steps, customers))
    events, invoices, outcomes = [], [], []

    def day(d) -> str:
        return (START + timedelta(days=int(d))).isoformat()

    for k in range(steps):
        t0, back = k * STEP, slice(max(0, k - 3), k)
        is_late = rng.random(customers) < _sig(-2.5 + 0.4 * complaints[back].sum(axis=0) + 0.6 * late[back].sum(axis=0))
        late[k] = is_late
        for i in range(customers):
            due = t0 + 15
            paid = due + int(rng.integers(3, 30)) if is_late[i] else due - int(rng.integers(0, 5))
            invoices.append((ids[i], day(due), day(paid) if paid < steps * STEP else "", int(rng.integers(50, 500))))
            if is_late[i]:
                outcomes.append((ids[i], day(due + 1)))
        for kind, lam in (("complaint", 0.4), ("chat", 1.0)):
            c = rng.poisson(lam, customers)
            if kind == "complaint":
                complaints[k] = c
            for i in np.repeat(np.arange(customers), c):
                events.append((ids[i], day(t0 + rng.integers(0, STEP)), kind))

    for name, rows, cols in (
        ("customers", [(i, day(0)) for i in ids], ["id", "start"]),
        ("events", events, ["id", "time", "kind"]),
        ("invoices", invoices, ["id", "due", "paid", "amount"]),
        ("late", outcomes, ["id", "time"]),
    ):
        pd.DataFrame(rows, columns=cols).to_csv(folder / f"{name}.csv", index=False)
    study = {
        "name": "Made-up customers: whose next invoice is paid late",
        "entity": {"file": "customers.csv", "id": "id", "start": "start", "tenure": False},
        "events": {"file": "events.csv", "time": "time", "kind": "kind"},
        "invoices": {"file": "invoices.csv", "due": "due", "paid": "paid", "amount": "amount"},
        "outcome": {"file": "late.csv", "time": "time", "label": "pays an invoice late in the next 30 days", "repeats": True},
        "snapshots": {"first": day(3 * STEP), "last": day((steps - 2) * STEP), "every_days": STEP, "lookback_days": 3 * STEP, "horizon_days": STEP},
        "split": {"test_from": day(20 * STEP)},
    }
    (folder / "study.json").write_text(json.dumps(study, indent=2) + "\n", encoding="utf-8")
    return folder / "study.json"
