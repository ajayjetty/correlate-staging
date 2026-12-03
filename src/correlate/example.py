"""The worked example: a made-up subscription business with effects planted on purpose.

Every number below is chosen here, so the right answer is known. `truth.json` records it. The point is to show
the engine recovers what was planted and does not report what was not. Nothing here is real data.

What is planted (effects are on the log-odds of leaving in the next 30 days):
- each support ticket in the last 90 days: +0.35
- each invoice paid late in the last 90 days: +0.80
- being on the basic plan instead of pro: +0.50
- a hidden "how much they use it" trait: -0.60 per unit. The engine never sees it. Logins rise with it, so logins
  move with staying, but logins themselves cause nothing.
- a discount offer in the last 90 days: -0.70, a real cause. Discounts go mostly to basic-plan customers, who leave
  more, so a plain comparison hides part of the benefit. Adjusting for the plan recovers the real effect.
- newsletter opens, webinar invites, seats, invoice totals and region: no effect at all. They are the placebos.
- not checked either way: tenure and days since the last event. Nothing was planted on them, but customers with
  the hidden low-usage trait leave early, so the ones who stay long are the high-usage ones. Tenure can then
  honestly move with staying. That is a real link in the data, made by who is left, not by tenure itself.
"""

from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

STEP = 30
START = date(2023, 1, 1)


def _sig(x):
    return 1 / (1 + np.exp(-x))


def make(folder: str | Path, customers: int = 3000, steps: int = 38, seed: int = 11, hidden: float = 0.6) -> Path:
    """`hidden` is the hidden trait's effect on leaving; the worked example uses 0.6. Logins still follow the trait."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    n = customers
    ids = np.array([f"C{i:05d}" for i in range(n)])
    start_step = rng.integers(0, 18, size=n)
    start_day = start_step * STEP + rng.integers(0, STEP, size=n)
    basic = rng.random(n) < 0.4
    seats = rng.integers(1, 40, size=n)
    region = rng.choice(["north", "south", "east", "west"], size=n)
    u = rng.normal(size=n)

    kinds = ["login", "support_ticket", "newsletter_open", "discount_offer", "webinar_invite"]
    counts = {k: np.zeros((steps, n)) for k in kinds}
    late = np.zeros((steps, n))
    active = np.zeros(n, bool)
    left = np.zeros(n, bool)
    events, invoices, churn = [], [], []

    def window(arr, k):
        return arr[max(0, k - 3) : k].sum(axis=0)

    for k in range(steps):
        t0 = k * STEP
        # An entity counts from the first step that starts after its start day.
        active |= (start_day < t0) & ~left
        tickets90 = window(counts["support_ticket"], k)
        late90 = window(late, k)
        disc90 = window(counts["discount_offer"], k) > 0
        z = -3.6 + 0.35 * tickets90 + 0.80 * late90 + 0.50 * basic - hidden * u - 0.70 * disc90
        go = active & (rng.random(n) < _sig(z))
        for i in np.where(go)[0]:
            churn.append((ids[i], t0 + rng.integers(0, STEP)))
        left |= go
        active &= ~go
        live = np.where(active | ((start_day >= t0) & (start_day < t0 + STEP)))[0]
        rate = {"login": np.exp(2.5 + 0.5 * u), "support_ticket": np.full(n, 0.35), "newsletter_open": np.full(n, 1.0)}
        # A customer who leaves this step is active until the day they leave. These events fall after the snapshot
        # on this grid, but a snapshot between grid days must not be able to tell a leaver by a missing month.
        gone = {c[0]: c[1] for c in churn[len(churn) - int(go.sum()) :]} if go.any() else {}
        for i in np.where(go)[0]:
            until = gone[ids[i]] - t0
            for kind, lam in rate.items():
                for d in rng.integers(0, until, size=rng.poisson(lam[i] * until / STEP)) if until > 0 else []:
                    events.append((ids[i], int(t0 + d), kind))
            for kind, chance in (("discount_offer", _sig(-3.0 + 1.6 * basic[i])), ("webinar_invite", 0.12)):
                d = int(rng.integers(0, STEP))
                if rng.random() < chance and d < until:
                    events.append((ids[i], t0 + d, kind))
            if until > 15:
                slow = rng.random() < 0.12
                invoices.append(
                    (
                        ids[i],
                        t0 + 15,
                        t0 + 15 + (int(rng.integers(5, 40)) if slow else -int(rng.integers(0, 5))),
                        int(seats[i]) * 20 + int(rng.integers(0, 400)),
                    )
                )
        for kind, lam in rate.items():
            c = rng.poisson(lam[live])
            counts[kind][k, live] = c
            for i, m in zip(live, c):
                lo = max(t0, start_day[i] + 1) if start_day[i] >= t0 else t0
                for d in rng.integers(lo, t0 + STEP, size=m) if lo < t0 + STEP else []:
                    events.append((ids[i], int(d), kind))
        on = np.where(active)[0]
        offer = rng.random(len(on)) < _sig(-3.0 + 1.6 * basic[on])
        invite = rng.random(len(on)) < 0.12
        for kind, mask in (("discount_offer", offer), ("webinar_invite", invite)):
            for i in on[mask]:
                counts[kind][k, i] = 1
                events.append((ids[i], int(t0 + rng.integers(0, STEP)), kind))
        is_late = rng.random(len(on)) < 0.12
        late[k, on] = is_late
        for i, lt in zip(on, is_late):
            due = t0 + 15
            paid = due + (int(rng.integers(5, 40)) if lt else -int(rng.integers(0, 5)))
            invoices.append((ids[i], due, paid, int(seats[i]) * 20 + int(rng.integers(0, 400))))

    def day(d):
        return (START + timedelta(days=int(d))).isoformat()

    pd.DataFrame(
        {"customer_id": ids, "signup_date": [day(d) for d in start_day], "plan": np.where(basic, "basic", "pro"), "seats": seats, "region": region}
    ).to_csv(folder / "customers.csv", index=False)
    ev = pd.DataFrame(events, columns=["customer_id", "day", "kind"]).sort_values(["day", "customer_id"])
    pd.DataFrame({"customer_id": ev.customer_id, "time": [day(d) for d in ev.day], "kind": ev.kind}).to_csv(folder / "events.csv", index=False)
    last = steps * STEP
    iv = pd.DataFrame(invoices, columns=["customer_id", "due", "paid", "amount"])
    pd.DataFrame(
        {"customer_id": iv.customer_id, "due_date": [day(d) for d in iv.due], "paid_date": [day(p) if p < last else "" for p in iv.paid], "amount": iv.amount}
    ).to_csv(folder / "invoices.csv", index=False)
    ch = pd.DataFrame(churn, columns=["customer_id", "day"])
    pd.DataFrame({"customer_id": ch.customer_id, "left_on": [day(d) for d in ch.day]}).to_csv(folder / "cancellations.csv", index=False)

    study = {
        "name": "Made-up subscription business: who leaves in the next 30 days",
        "entity": {
            "file": "customers.csv",
            "id": "customer_id",
            "start": "signup_date",
            "attributes": {"plan": "category", "seats": "number", "region": "category"},
        },
        "events": {"file": "events.csv", "time": "time", "kind": "kind"},
        "invoices": {"file": "invoices.csv", "due": "due_date", "paid": "paid_date", "amount": "amount"},
        "outcome": {"file": "cancellations.csv", "time": "left_on", "label": "cancels in the next 30 days", "repeats": False},
        "snapshots": {"first": day(6 * STEP), "last": day((steps - 2) * STEP), "every_days": STEP, "lookback_days": 3 * STEP, "horizon_days": STEP},
        "split": {"test_from": day(26 * STEP)},
        "causes": [
            {
                "treatment": "discount_offer_count",
                "confounders": ["login_count", "plan=basic", "support_ticket_count", "late_invoices"],
                "assumptions": [
                    "Discounts were offered based on the customer's plan, and on nothing else that also drives cancelling.",
                    "The plan on record is the plan the customer was on when the offer was made.",
                    "Every customer, on either plan, could have been offered a discount.",
                ],
            },
            {
                "treatment": "webinar_invite_count",
                "confounders": ["login_count", "plan=basic", "tenure_days", "support_ticket_count", "late_invoices"],
                "assumptions": [
                    "Webinar invites went to every active customer with the same chance each month.",
                    "Tenure and recent activity are adjusted for in case invites were not quite at random.",
                    "Every customer could have been invited.",
                ],
            },
        ],
    }
    (folder / "study.json").write_text(json.dumps(study, indent=2) + "\n", encoding="utf-8")
    truth = {
        "note": "Planted effects on the log-odds of cancelling in the next 30 days, per unit. Made-up data.",
        "associations": {"support_ticket_count": 0.35, "late_invoices": 0.80, "plan=basic": 0.50},
        "placebos": ["newsletter_open_count", "webinar_invite_count", "seats", "invoiced_amount"],
        "proxy_of_hidden_trait": {"login_count": "negative"},
        "causes": {"discount_offer_count": -0.70, "webinar_invite_count": 0.0},
    }
    (folder / "truth.json").write_text(json.dumps(truth, indent=2) + "\n", encoding="utf-8")
    return folder / "study.json"
